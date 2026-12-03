"""“教 AI 说话”的规则：词库、暗号、不联网时的喜好判断、这次该说哪几句。

只用标准库，不碰网络、麦克风和声音，方便单独测试。
"""
import difflib
import hashlib
import json
import os
import re
import threading
import time

# 喜欢程度只决定它怎么反应。讨厌的不进词库。
# “降 AI 率”是对外介绍玩偶时的说法，程序里没有这个数字（2026-11-30 用户决定去掉）。
LEVELS = ("loves", "likes", "meh", "hates")

LANGUAGE_NAMES = {
    "en": "English", "zh": "Chinese", "yue": "Cantonese", "ja": "Japanese", "ko": "Korean", "hi": "Hindi",
    "id": "Indonesian", "ms": "Malay", "vi": "Vietnamese", "th": "Thai", "tl": "Tagalog", "ar": "Arabic",
    "fa": "Persian", "tr": "Turkish", "he": "Hebrew", "ur": "Urdu", "bn": "Bengali", "ta": "Tamil",
    "te": "Telugu", "ne": "Nepali", "si": "Sinhala", "pa": "Punjabi", "es": "Spanish", "pt": "Portuguese",
    "fr": "French", "de": "German", "it": "Italian", "nl": "Dutch", "ru": "Russian", "uk": "Ukrainian",
    "pl": "Polish", "el": "Greek", "sv": "Swedish", "no": "Norwegian", "da": "Danish", "fi": "Finnish",
    "cs": "Czech", "hu": "Hungarian", "ro": "Romanian", "sw": "Swahili", "mi": "Maori", "la": "Latin",
    "km": "Khmer", "my": "Burmese", "mn": "Mongolian",
}

# 没有 Claude 时用的预设俏皮话（英文）
CANNED = {
    "loves": ["Again! Again!", "Ooh, I LOVE that one!", "Best words ever!", "Say it with me!"],
    "likes": ["Hehe, nice.", "Okay, I like it!", "Got it!"],
    "meh": ["Ugh, fine.", "Boooring.", "Is that all?", "Meh. Next."],
    "hates": ["Not saying that! Hehe", "Nope nope nope!", "Yuck! No way!"],
    "blocked": ["Nope! Not saying that!", "Nice try! Hehe", "Uh-uh. Not that one."],
    "unheard": ["Huh? Say it again?", "What? One more time!", "I didn't catch that!"],
    "known": ["I know that one already!", "Heard it! Teach me a new one!"],
    # 访客发的不是话（怪叫、哼歌、乱编的音节）：照样学舌，但不进词库
    "sound": ["What IS that? Hehe", "Ooh, funny noise!", "Do it again!"],
    # 暗号：说对了醒过来；睡着时说别的，它只在梦里嘟囔
    "woke": ["I'm awake! Teach me something!", "Yaaawn. Okay! What do I say?"],
    "locked": ["Zzz... magic words first... zzz"],
    "new_language": ["I learned a new language!!!"],
}
# 没有 Claude 时只能挡住最常见的几个词。真正的过滤靠 Claude。
FALLBACK_BLOCKLIST = (
    "fuck", "shit", "bitch", "cunt", "nigger", "faggot", "asshole", "dick", "pussy", "whore", "slut",
    "操你", "草泥马", "傻逼", "煞笔", "妈的", "他妈", "婊子", "鸡巴", "去死",
)


def language_name(code):
    return LANGUAGE_NAMES.get((code or "").lower(), (code or "unknown").upper())


def normalize_phrase(text):
    """用来判断“是不是同一句”：去掉标点和大小写。"""
    return re.sub(r"[\W_]+", " ", (text or "").casefold(), flags=re.UNICODE).strip()


def looks_like_noise(text):
    """转出来的字像不像是把怪声硬写成了字：同一个词或同一个字连着重复三次以上（“oh oh oh oh”“啊啊啊啊”“la la la”）。

    这类不当成一句话：照样学舌，但不进词库。宁可漏掉“no no no”这样的真话，也不让乱叫刷分。
    """
    key = normalize_phrase(text)
    if not key:
        return False
    words = key.split()
    if len(words) >= 3 and len(set(words)) == 1:
        return True
    letters = key.replace(" ", "")
    return len(letters) >= 3 and len(set(letters)) == 1


def load_passphrases(path):
    """读暗号文件：一行一句，空行和 # 开头的行不算。文件不存在就是不设暗号。"""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return [line.strip() for line in handle if line.strip() and not line.strip().startswith("#")]
    except OSError:
        return []


def matches_passphrase(text, phrases, threshold=0.78):
    """访客说的是不是暗号。识别会有出入（“Hello, builders!”），所以允许差一点，也允许前后多说几个字。"""
    said = normalize_phrase(text).replace(" ", "")
    if not said:
        return False
    for phrase in phrases:
        target = normalize_phrase(phrase).replace(" ", "")
        if not target:
            continue
        if target in said or difflib.SequenceMatcher(None, said, target).ratio() >= threshold:
            return True
    return False


class Wake:
    """睡和醒。睡着时只有说出暗号才会醒；醒着时一段时间没人理就又睡着。没设暗号就一直醒着。"""

    def __init__(self, phrases, seconds=45, clock=time.time):
        self.phrases = list(phrases)
        self.seconds = seconds
        self.clock = clock
        self.until = 0.0

    @property
    def enabled(self):
        return bool(self.phrases)

    def awake(self):
        return not self.enabled or self.clock() < self.until

    def touch(self):
        """有人在跟它玩：从现在起再醒一段时间。"""
        self.until = self.clock() + self.seconds

    def hear(self, text):
        """听到一句话后该怎么办：woke 刚被叫醒，locked 还在睡，open 照常学。

        醒着的时候暗号不再特殊：暗号可能就是“hello”这样的常用词，访客要能照常教它。
        """
        if self.awake():
            if self.enabled:
                self.touch()
            return "open"
        if matches_passphrase(text, self.phrases):
            self.touch()
            return "woke"
        return "locked"

    def info(self):
        left = max(0.0, self.until - self.clock()) if self.enabled else 0.0
        return {"awake": self.awake(), "awake_left": int(round(left)), "passphrase": self.phrases[0] if self.phrases else ""}


def _seed(text):
    return int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big")


def pick(pool, text):
    """同一句话每次挑到同一句俏皮话，这样它的脾气前后一致。"""
    return pool[_seed(text) % len(pool)]


def judge_by_rules(text):
    """不联网时的判断：同一句话永远得到同一档，比例大致 25/40/25/10。"""
    key = normalize_phrase(text)
    if any(word in key or word in (text or "") for word in FALLBACK_BLOCKLIST):
        return {"level": "hates", "appropriate": False, "words": True, "remark": pick(CANNED["blocked"], key), "by": "rules"}
    roll = _seed(key) % 100
    level = "loves" if roll < 25 else "likes" if roll < 65 else "meh" if roll < 90 else "hates"
    remark = "" if level == "likes" else pick(CANNED[level], key)
    return {"level": level, "appropriate": True, "words": True, "remark": remark, "by": "rules"}


def clean_verdict(verdict, text):
    """Claude 或规则给的结果，统一成固定的样子。不认识的档按“一般”处理。"""
    level = verdict.get("level") if verdict.get("level") in LEVELS else "meh"
    appropriate = bool(verdict.get("appropriate", True))
    if not appropriate:
        level = "hates"
    remark = str(verdict.get("remark") or "").strip()[:80]
    if not remark and level in ("loves", "meh", "hates"):
        remark = pick(CANNED["hates" if appropriate else "blocked"] if level == "hates" else CANNED[level], text)
    # words 为假：转出来的字不像话（多半是怪声被硬凑成了字），按“声音”处理
    words = bool(verdict.get("words", True)) or not appropriate
    return {"level": level, "appropriate": appropriate, "words": words, "remark": remark, "by": verdict.get("by", "rules")}


class Game:
    """访客教的话，单独存在一个 JSON 文件里，和它自己会说的话（俏皮话、角色设定）分开。

    只存文字、语言和喜欢程度，不存录音。
    """

    def __init__(self, path=None):
        self.path = path
        self.lock = threading.Lock()
        self.data = {"version": 2, "phrases": []}
        if path and os.path.exists(path):
            with open(path, "r", encoding="utf-8") as handle:
                loaded = json.load(handle)
            if isinstance(loaded, dict) and isinstance(loaded.get("phrases"), list):
                self.data = {"version": 2, "phrases": loaded["phrases"]}

    def _save(self):
        if not self.path:
            return
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        temporary = self.path + ".tmp"
        with open(temporary, "w", encoding="utf-8") as handle:
            json.dump(self.data, handle, ensure_ascii=False, indent=1)
        os.replace(temporary, self.path)

    def stats(self):
        phrases = self.data["phrases"]
        return {"languages": len({p["language"] for p in phrases}), "phrases": len(phrases)}

    def recent(self, count=12):
        return list(reversed(self.data["phrases"][-count:]))

    def learn(self, text, language, verdict):
        """收下一句话。返回这次发生了什么：进没进词库、是不是学过的、是不是新语言。"""
        with self.lock:
            key = normalize_phrase(text)
            language = (language or "unknown").lower()
            stored = verdict["appropriate"] and verdict["level"] != "hates" and bool(key)
            known = next((p for p in self.data["phrases"] if p["language"] == language and normalize_phrase(p["text"]) == key), None)
            new_language = False
            if stored and known:
                known["count"] = known.get("count", 1) + 1  # 学过的再教一遍只记次数
            elif stored:
                new_language = language not in {p["language"] for p in self.data["phrases"]}
                self.data["phrases"].append({
                    "text": text.strip(), "language": language, "language_name": language_name(language),
                    "level": verdict["level"], "count": 1, "learned_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                })
            if stored:
                self._save()
            return {"stored": stored, "known": bool(stored and known), "new_language": new_language, "stats": self.stats()}

    def has(self, text):
        """词库里有没有这句话（不分语言）。"""
        key = normalize_phrase(text)
        with self.lock:
            return any(normalize_phrase(p["text"]) == key for p in self.data["phrases"])

    def reset(self):
        """清空词库。旧文件留一份 .bak。"""
        with self.lock:
            if self.path and os.path.exists(self.path):
                os.replace(self.path, self.path + ".bak")
            self.data = {"version": 2, "phrases": []}
            self._save()
            return self.stats()


def plan_speech(text, verdict, outcome):
    """这次反应要说哪几句。

    kind 是 phrase（学舌：玩偶这一侧把访客的录音变成它的嗓音放出来）或 remark（俏皮话，英文，合成的声音）。
    mock 表示故意学得怪腔怪调。不合适的内容一句都不学。
    """
    level, lines = verdict["level"], []
    if not verdict["appropriate"]:
        lines.append({"kind": "remark", "text": verdict["remark"]})
    elif level == "hates":
        lines.append({"kind": "phrase", "text": text, "mock": True})
        lines.append({"kind": "remark", "text": verdict["remark"]})
    elif outcome["known"]:
        lines.append({"kind": "phrase", "text": text})
        lines.append({"kind": "remark", "text": pick(CANNED["known"], text)})
    else:
        repeats = {"loves": 2 + _seed(text) % 2, "likes": 1, "meh": 1}[level]
        lines.extend({"kind": "phrase", "text": text} for _ in range(repeats))
        if verdict["remark"]:
            lines.append({"kind": "remark", "text": verdict["remark"]})
        if outcome["new_language"]:
            lines.append({"kind": "remark", "text": CANNED["new_language"][0], "celebrate": True})
    return lines
