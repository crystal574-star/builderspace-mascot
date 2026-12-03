"""电脑这一侧的三样能力：听（Whisper）、想（Claude）、说（edge-tts）。

每一样都可能不可用（没装、没网、没 key）。不可用时返回 None 或退回本机规则，
由 server.py 决定怎么兜底，游戏不会停。
"""
import asyncio
import hashlib
import json
import os
import tempfile
import threading
import time

import game

HERE = os.path.dirname(os.path.abspath(__file__))


def log(*parts):
    print("[sim]", *parts, flush=True)


# 最响的四分之一秒低于这个音量，就当没说话。0.015 大约是 -36 dBFS。试玩后可以调。
QUIET_RMS = 0.015
# Whisper 对每个片段有两个把握程度：平均对数概率（越接近 0 越有把握）和“这段不是说话”的概率。
# 2026-11-30 只用两个合成样本定的：一句清楚的英文是 -0.40 / 0.00，一段哼声被转成“Oh, oh, oh, oh.”是 -0.91 / 0.54。
# 门槛划在中间。真人、口音、噪声下要重新调。
MIN_LOGPROB = -0.8
MAX_NO_SPEECH = 0.5


def loudest_rms(samples, window=4000):
    """一段 16 kHz 声音里，最响的那一小段（默认 0.25 秒）的音量。"""
    import numpy as np
    squares = np.asarray(samples, dtype=np.float64) ** 2
    if len(squares) <= window:
        return float(np.sqrt(squares.mean())) if len(squares) else 0.0
    sums = np.cumsum(squares)
    windows = sums[window:] - sums[:-window]
    return float(np.sqrt(windows.max() / window))


class Ears:
    """Whisper 在本机转文字、认语言。模型第一次用时从 Hugging Face 下载。"""

    def __init__(self, size=None):
        self.size = size or os.environ.get("TEACH_WHISPER_MODEL", "small")
        self.model = None
        self.status = "loading"  # loading / ready / unavailable
        self.reason = ""
        threading.Thread(target=self._load, daemon=True).start()

    def _load(self):
        try:
            from faster_whisper import WhisperModel
            self.model = WhisperModel(self.size, device="cpu", compute_type="int8")
            self.status = "ready"
            log("Whisper 模型就绪：", self.size)
        except Exception as error:  # 没装、没网下不了模型，都算不可用
            self.status, self.reason = "unavailable", f"{type(error).__name__}: {error}"
            log("Whisper 不可用：", self.reason)

    def transcribe(self, audio_bytes, suffix=".webm", hint=None):
        """返回 {sound, text, language, confidence}；不可用返回 None。录音用完就删。

        sound 为假：太短或太安静，等于没说。
        sound 为真而 text 为空：有声音但不是话（怪叫、哼歌），或者 Whisper 把握太低。
        hint：提示 Whisper 可能会听到哪句话（玩偶睡着、在等暗号时用），能让暗号认得更准。
        """
        if self.status != "ready":
            return None
        handle = tempfile.NamedTemporaryFile(suffix=suffix, delete=False)
        try:
            handle.write(audio_bytes)
            handle.close()
            from faster_whisper.audio import decode_audio
            samples = decode_audio(handle.name)  # 16 kHz 单声道
            if len(samples) < 0.3 * 16000 or loudest_rms(samples) < QUIET_RMS:
                return {"sound": False, "text": "", "language": "unknown", "confidence": 0.0}
            segments, info = self.model.transcribe(samples, beam_size=5, vad_filter=True,
                                                    condition_on_previous_text=False, initial_prompt=hint)
            # 把握太低的片段不要：宁可当成“声音”去学舌，也不要硬凑出几个字
            kept = [s for s in segments if s.no_speech_prob < MAX_NO_SPEECH and s.avg_logprob > MIN_LOGPROB]
            text = " ".join(s.text.strip() for s in kept).strip()
            if game.looks_like_noise(text):
                text = ""
            return {"sound": True, "text": text, "language": info.language,
                    "confidence": round(float(info.language_probability), 2)}
        except Exception as error:
            log("转文字失败：", type(error).__name__, error)
            return {"sound": True, "text": "", "language": "unknown", "confidence": 0.0}
        finally:
            try:
                os.unlink(handle.name)
            except OSError:
                pass


VERDICT_SCHEMA = {
    "type": "object",
    "properties": {
        "level": {"type": "string", "enum": list(game.LEVELS)},
        "appropriate": {"type": "boolean"},
        "words": {"type": "boolean"},
        "remark": {"type": "string"},
    },
    "required": ["level", "appropriate", "words", "remark"],
    "additionalProperties": False,
}


class Brain:
    """Claude 决定有多喜欢这句话。出任何问题都退回 game.judge_by_rules。"""

    def __init__(self):
        self.model = os.environ.get("TEACH_MODEL", "claude-opus-5-5")
        with open(os.path.join(HERE, "persona.txt"), "r", encoding="utf-8") as handle:
            self.persona = handle.read()
        self.client = None
        self.status = "untried"  # untried / claude / rules
        self.reason = ""
        try:
            import anthropic
            self.anthropic = anthropic
            # 展台上等不起：8 秒没回来就用本机规则，不重试
            self.client = anthropic.Anthropic(timeout=8.0, max_retries=0)
        except Exception as error:
            self.anthropic = None
            self.status, self.reason = "rules", f"{type(error).__name__}: {error}"

    def judge(self, text, language):
        if self.client is None:
            return game.judge_by_rules(text)
        anthropic = self.anthropic
        try:
            response = self.client.beta.messages.create(
                model=self.model,
                max_tokens=2000,
                system=self.persona,
                # 思考关不掉，用 low 压低等待时间
                output_config={"effort": "low", "format": {"type": "json_schema", "schema": VERDICT_SCHEMA}},
                # 被安全分类器拒绝时，由服务端换到备用模型再试一次
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                messages=[{"role": "user", "content":
                           f"Language: {game.language_name(language)}\n<phrase>\n{text}\n</phrase>"}],
            )
            if response.stop_reason == "refusal":
                # 模型拒绝处理，当作不合适的内容
                self.status, self.reason = "claude", ""
                return {"level": "hates", "appropriate": False, "words": True, "remark": "", "by": "claude"}
            body = next((block.text for block in response.content if block.type == "text"), "")
            verdict = json.loads(body)
            verdict["by"] = "claude"
            self.status, self.reason = "claude", ""
            return verdict
        except anthropic.AuthenticationError:
            self._fell_back("没有可用的 API key")
        except anthropic.PermissionDeniedError:
            self._fell_back("API key 没有权限")
        except anthropic.RateLimitError:
            self._fell_back("请求太频繁")
        except anthropic.APIStatusError as error:
            self._fell_back(f"API 返回 {error.status_code}")
        except anthropic.APIConnectionError:
            self._fell_back("连不上网络或超时")
        except (ValueError, TypeError) as error:  # 没找到 key、返回的不是 JSON
            if "authentication" in str(error).lower():
                self._fell_back("没有找到 API key（在终端里设置 ANTHROPIC_API_KEY 后重启服务）")
            else:
                self._fell_back(f"{type(error).__name__}: {error}")
        return game.judge_by_rules(text)

    def _fell_back(self, reason):
        self.status, self.reason = "rules", reason
        log("Claude 不可用，改用本机规则：", reason)


class Voice:
    """edge-tts 合成玩偶的声音。固定一个多语言声音、调高音调。合成结果按内容缓存成 mp3。"""

    def __init__(self, folder):
        self.folder = folder
        self.voice = os.environ.get("TEACH_VOICE", "en-US-AvaMultilingualNeural")
        self.pitch = os.environ.get("TEACH_PITCH", "+45Hz")
        self.rate = os.environ.get("TEACH_RATE", "+8%")
        self.status = "untried"  # untried / edge-tts / unavailable
        self.reason = ""
        self.pending = {}
        self.failed_at = 0.0
        self.lock = threading.Lock()
        os.makedirs(folder, exist_ok=True)
        try:
            import edge_tts
            self.edge_tts = edge_tts
        except Exception as error:
            self.edge_tts = None
            self.status, self.reason = "unavailable", f"{type(error).__name__}: {error}"

    def name_for(self, text):
        key = "|".join((self.voice, self.pitch, self.rate, text))
        return hashlib.sha256(key.encode("utf-8")).hexdigest()[:24] + ".mp3"

    def cached(self, text):
        name = self.name_for(text)
        return name if os.path.exists(os.path.join(self.folder, name)) else None

    def speak(self, text, timeout=7.0):
        """返回 mp3 文件名；合成不了返回 None（页面会改成变调回放录音）。"""
        if not text or self.edge_tts is None:
            return None
        name = self.name_for(text)
        path = os.path.join(self.folder, name)
        if os.path.exists(path):
            return name
        temporary = path + ".part"

        async def synthesize():
            talk = self.edge_tts.Communicate(text, self.voice, rate=self.rate, pitch=self.pitch)
            await asyncio.wait_for(talk.save(temporary), timeout)

        try:
            asyncio.run(synthesize())
            if os.path.getsize(temporary) < 200:
                raise ValueError("合成出来的声音是空的")
            os.replace(temporary, path)
            self.status, self.reason = "edge-tts", ""
            return name
        except Exception as error:
            self.status, self.reason = "unavailable", f"{type(error).__name__}: {error}"
            log("edge-tts 不可用：", self.reason)
            try:
                os.unlink(temporary)
            except OSError:
                pass
            return None

    def start(self, text, pool):
        """开始合成但不等它：先把文件名交出去，页面来取 /audio/<名字> 时再等（见 wait）。

        合成一句要 2–5 秒，这样玩偶可以先说前一句，后一句边说边合成。
        刚失败过（多半是断网）的 30 秒内不再尝试，直接返回 None 让页面走回放。
        """
        if not text or self.edge_tts is None:
            return None
        name = self.name_for(text)
        if os.path.exists(os.path.join(self.folder, name)):
            return name
        with self.lock:
            job = self.pending.get(name)
            if job is not None and not job.done():
                return name
            self.pending.pop(name, None)  # 上次没合成出来的，重新来
            if time.time() - self.failed_at < 30:
                return None
            self.pending[name] = pool.submit(self._speak_and_note, text)
        return name

    def _speak_and_note(self, text):
        name = self.speak(text)
        if name is None:
            self.failed_at = time.time()
        return name

    def wait(self, name, timeout=9.0):
        """等某个正在合成的文件。返回它最后有没有合成出来。"""
        with self.lock:
            job = self.pending.get(name)
        if job is not None:
            try:
                job.result(timeout)
            except Exception:
                pass
            with self.lock:
                self.pending.pop(name, None)
        return os.path.exists(os.path.join(self.folder, name))

    def prewarm(self, lines, pool):
        """预设的俏皮话开机时先合成好，之后不用等。"""
        def run():
            failures = 0
            for line in lines:
                if self.cached(line) is not None:
                    continue
                # 开机时不赶时间：多等一会儿；偶尔超时就歇几秒再试下一句，连着三次不行才算没网
                if self.speak(line, timeout=15.0) is None:
                    failures += 1
                    if failures >= 3:
                        return
                    time.sleep(4)
                else:
                    failures = 0
        pool.submit(run)

    def forget(self, text):
        """不合适的内容不留声音文件。"""
        name = self.name_for(text)
        self.wait(name)
        try:
            os.unlink(os.path.join(self.folder, name))
        except OSError:
            pass
