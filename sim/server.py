"""“教 AI 说话”本机模拟的服务。只监听本机，给 sim/web/ 的玩偶网页用。

    .venv/bin/python sim/server.py            # http://127.0.0.1:8878

接口：
    GET  /api/state         现在的词库、睡醒状态和三样能力的状态
    POST /api/teach         请求体是一段录音，返回玩偶的反应
    POST /api/teach-text    {"text": "...", "language": "ja"}，不用麦克风直接教一句（测试用）
    POST /api/reset         清空词库（旧文件留 .bak）
"""
import argparse
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import game  # noqa: E402
import services  # noqa: E402

DATA = os.path.join(ROOT, "local", "sim")
AUDIO = os.path.join(DATA, "audio")
MAX_UPLOAD = 8 * 1024 * 1024
STATIC = {
    "/": (os.path.join(HERE, "web", "index.html"), "text/html; charset=utf-8"),
    "/app.js": (os.path.join(HERE, "web", "app.js"), "text/javascript; charset=utf-8"),
    "/styles.css": (os.path.join(HERE, "web", "styles.css"), "text/css; charset=utf-8"),
    # 脸的画法直接用表情预览的那一份，不复制
    "/face-model.js": (os.path.join(ROOT, "preview", "face-model.js"), "text/javascript; charset=utf-8"),
}
SUFFIX = {"audio/webm": ".webm", "audio/mp4": ".mp4", "audio/ogg": ".ogg", "audio/wav": ".wav", "audio/x-wav": ".wav",
          "audio/mpeg": ".mp3"}


def page_version():
    """页面文件最后一次改动的时间。页面发现这个数变了就自己刷新，免得开着旧页面配新服务。"""
    return str(int(max(os.path.getmtime(path) for path, _ in STATIC.values())))


class Mascot:
    """把听、想、说和规则串起来。"""

    def __init__(self, store_path, audio_folder, ears=True):
        self.game = game.Game(store_path)
        self.ears = services.Ears() if ears else None
        self.brain = services.Brain()
        self.voice = services.Voice(audio_folder)
        self.pool = ThreadPoolExecutor(max_workers=6)
        self.turns = 0
        # 暗号：睡着时只有说出暗号才醒；醒着时这么多秒没人理就又睡着
        self.wake = game.Wake(game.load_passphrases(os.path.join(HERE, "passphrase.txt")),
                              seconds=float(os.environ.get("TEACH_AWAKE_SECONDS", "45")))
        self.voice.prewarm([line for lines in game.CANNED.values() for line in lines], self.pool)

    def modes(self):
        return {
            "ears": {"status": self.ears.status if self.ears else "unavailable", "reason": self.ears.reason if self.ears else "已关闭",
                     "model": self.ears.size if self.ears else ""},
            "brain": {"status": self.brain.status, "reason": self.brain.reason, "model": self.brain.model},
            "voice": {"status": self.voice.status, "reason": self.voice.reason, "voice": self.voice.voice},
        }

    def state(self):
        return {"stats": self.game.stats(), "recent": self.game.recent(), "modes": self.modes(),
                "page": page_version(), **self.wake.info()}

    # ---- 入口：先过暗号这一关，再决定学不学 ----
    def hear_audio(self, audio_bytes, suffix):
        awake = self.wake.awake()
        if len(audio_bytes) < 1500:  # 按得太短，什么都没录到
            return self._finish(self.unheard() if awake else self.asleep(mumble=False))
        # 睡着时提示 Whisper 留意暗号，认得更准
        hint = None if awake else ". ".join(self.wake.phrases) + "."
        heard = self.ears.transcribe(audio_bytes, suffix, hint=hint) if self.ears else None
        if heard is None:
            # 没有 Whisper 就认不出暗号，这时不设门槛：只学舌，不进词库
            self.wake.touch()
            return self._finish(self.sound())
        if not heard["sound"]:
            return self._finish(self.unheard() if awake else self.asleep(mumble=False))
        # 学舌用的是访客自己的录音，所以这条路不用给“学到的那句”合成声音
        return self._gate(heard["text"], lambda: self.teach_text(heard["text"], heard["language"], heard["confidence"],
                                                                 synth_phrase=False) if heard["text"] else self.sound())

    def hear_text(self, text, language):
        return self._gate(text, lambda: self.teach_text(text, language))

    def _gate(self, text, proceed):
        outcome = self.wake.hear(text)
        if outcome == "woke":
            result = self.remark_only("woke")
        elif outcome == "locked":
            result = self.asleep(mumble=True)  # 睡着时说的话不发给 Claude，也不学
        else:
            result = proceed()
        return self._finish(result)

    def _finish(self, result):
        result.update(self.wake.info())
        return result

    def remark_only(self, kind):
        stats = self.game.stats()
        line = game.pick(game.CANNED[kind], self._turn())
        return {"heard": True, "level": kind, "stored": False,
                "say": [{"kind": "remark", "text": line, "audio": self._audio_url(self.voice.start(line, self.pool))}],
                "stats": stats, "modes": self.modes()}

    def asleep(self, mumble):
        """还在睡：说的不是暗号。mumble 为真时在梦里嘟囔一句，提醒要说暗号。"""
        result = self.remark_only("locked")
        if not mumble:
            result["say"] = []
        return result

    def sound(self):
        """有声音但不是话：学舌，说一句俏皮话，不进词库，不降 AI 率。"""
        stats = self.game.stats()
        line = game.pick(game.CANNED["sound"], self._turn())
        return {"heard": True, "understood": False, "sound": True, "level": "sound", "stored": False,
                "say": [{"kind": "phrase", "text": "", "audio": None},
                        {"kind": "remark", "text": line, "audio": self._audio_url(self.voice.start(line, self.pool))}],
                "stats": stats, "modes": self.modes()}

    def unheard(self):
        line = game.pick(game.CANNED["unheard"], self._turn())
        return {"heard": False, "say": [{"kind": "remark", "text": line, "audio": self._audio_url(self.voice.start(line, self.pool))}],
                "stats": self.game.stats(), "modes": self.modes()}

    def teach_text(self, text, language, confidence=None, synth_phrase=True):
        """synth_phrase：没有录音可学舌时（打字测试），才给“学到的那句”合成声音。"""
        text = re.sub(r"\s+", " ", text).strip()[:200]
        if not game.normalize_phrase(text):
            return self.unheard()
        if game.looks_like_noise(text):
            return self.sound()
        if synth_phrase:
            # 判断喜好和合成同时进行；声音不等合成完就把地址交给页面，省下几秒
            self.voice.start(text, self.pool)
        verdict = game.clean_verdict(self.brain.judge(text, language), text)
        if not verdict["words"]:
            if synth_phrase:
                self.pool.submit(self.voice.forget, text)
            return self.sound()
        outcome = self.game.learn(text, language, verdict)
        lines = game.plan_speech(text, verdict, outcome)
        for line in lines:
            wanted = line["kind"] == "remark" or synth_phrase
            line["audio"] = self._audio_url(self.voice.start(line["text"], self.pool)) if wanted else None
        if synth_phrase and not outcome["stored"] and not self.game.has(text):
            self.pool.submit(self.voice.forget, text)  # 讨厌的和不合适的不留声音
        return {
            "heard": True, "understood": True, "text": text if verdict["appropriate"] else "", "blocked": not verdict["appropriate"],
            "language": language, "language_name": game.language_name(language), "confidence": confidence,
            "level": verdict["level"], "judged_by": verdict["by"], "say": lines,
            "stored": outcome["stored"], "known": outcome["known"], "new_language": outcome["new_language"],
            "stats": outcome["stats"], "modes": self.modes(),
        }

    def _turn(self):
        """每次互动换一个数，预设的俏皮话才会轮着说。"""
        self.turns += 1
        return str(self.turns)

    @staticmethod
    def _audio_url(name):
        return f"/audio/{name}" if name else None


class Handler(BaseHTTPRequestHandler):
    mascot = None

    def log_message(self, pattern, *args):
        if "/api/" in (args[0] if args else ""):
            services.log(pattern % args)

    def _send(self, status, body, content_type="application/json; charset=utf-8"):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _file(self, path, content_type):
        try:
            with open(path, "rb") as handle:
                self._send(200, handle.read(), content_type)
        except OSError:
            self._send(404, {"error": "not found"})

    def _body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > MAX_UPLOAD:
            return None
        return self.rfile.read(length)

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in STATIC:
            self._file(*STATIC[path])
        elif path == "/api/state":
            self._send(200, self.mascot.state())
        elif re.fullmatch(r"/audio/[0-9a-f]{24}\.mp3", path):
            name = path.rsplit("/", 1)[1]
            self.mascot.voice.wait(name)  # 还在合成的话等它一下
            self._file(os.path.join(AUDIO, name), "audio/mpeg")
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        try:
            if path == "/api/teach":
                body = self._body()
                if body is None:
                    return self._send(400, {"error": "录音是空的或者太大"})
                kind = (self.headers.get("Content-Type") or "audio/webm").split(";")[0].strip().lower()
                self._send(200, self.mascot.hear_audio(body, SUFFIX.get(kind, ".webm")))
            elif path == "/api/teach-text":
                payload = json.loads(self._body() or b"{}")
                text = str(payload.get("text") or "")
                language = re.sub(r"[^a-z]", "", str(payload.get("language") or "en").lower())[:8] or "en"
                self._send(200, self.mascot.hear_text(text, language))
            elif path == "/api/reset":
                self._send(200, {"stats": self.mascot.game.reset()})
            else:
                self._send(404, {"error": "not found"})
        except json.JSONDecodeError:
            self._send(400, {"error": "请求不是合法的 JSON"})
        except Exception as error:  # 展台上不能因为一次请求出错就停
            services.log("请求出错：", type(error).__name__, error)
            self._send(500, {"error": f"{type(error).__name__}: {error}"})


def main():
    parser = argparse.ArgumentParser(description="“教 AI 说话”本机模拟")
    parser.add_argument("--port", type=int, default=8878)
    parser.add_argument("--no-whisper", action="store_true", help="不加载 Whisper（只想看页面和反应时用）")
    arguments = parser.parse_args()
    Handler.mascot = Mascot(os.path.join(DATA, "vocab.json"), AUDIO, ears=not arguments.no_whisper)
    server = ThreadingHTTPServer(("127.0.0.1", arguments.port), Handler)
    services.log(f"打开 http://127.0.0.1:{arguments.port}  （Ctrl+C 停止）")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
