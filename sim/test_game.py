"""规则测试：.venv/bin/python -m unittest discover -s sim -v（只用标准库，不联网）。"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game  # noqa: E402


def verdict(level, appropriate=True, remark="ok"):
    return game.clean_verdict({"level": level, "appropriate": appropriate, "remark": remark, "by": "test"}, "x")


class Learning(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.folder.name, "sub", "vocab.json")
        self.game = game.Game(self.path)

    def tearDown(self):
        self.folder.cleanup()

    def test_first_phrase_is_stored_and_counts_as_a_new_language(self):
        outcome = self.game.learn("こんにちは", "ja", verdict("likes"))
        self.assertTrue(outcome["stored"])
        self.assertTrue(outcome["new_language"])
        self.assertEqual(outcome["stats"], {"languages": 1, "phrases": 1})
        self.assertNotIn("ai_rate", outcome["stats"])

    def test_same_phrase_again_is_known_and_not_stored_twice(self):
        self.game.learn("Hello there!", "en", verdict("likes"))
        outcome = self.game.learn("  hello THERE ", "en", verdict("loves"))
        self.assertTrue(outcome["known"])
        self.assertFalse(outcome["new_language"])
        self.assertEqual(self.game.stats()["phrases"], 1)
        self.assertEqual(self.game.data["phrases"][0]["count"], 2)

    def test_hated_and_inappropriate_phrases_are_not_stored(self):
        for v in (verdict("hates"), verdict("loves", appropriate=False)):
            outcome = self.game.learn("homework", "en", v)
            self.assertFalse(outcome["stored"])
        self.assertEqual(self.game.stats()["phrases"], 0)

    def test_second_language_gets_the_bonus_once(self):
        self.game.learn("hello", "en", verdict("meh"))
        first = self.game.learn("bonjour", "fr", verdict("meh"))
        second = self.game.learn("merci", "fr", verdict("meh"))
        self.assertTrue(first["new_language"])
        self.assertFalse(second["new_language"])
        self.assertEqual(self.game.stats()["languages"], 2)

    def test_survives_restart_and_reset_keeps_a_backup(self):
        self.game.learn("g'day", "en", verdict("loves"))
        again = game.Game(self.path)
        self.assertEqual(again.stats(), self.game.stats())
        self.assertEqual(again.reset(), {"languages": 0, "phrases": 0})
        self.assertTrue(os.path.exists(self.path + ".bak"))
        self.assertEqual(game.Game(self.path).stats()["phrases"], 0)


class Verdicts(unittest.TestCase):
    def test_rules_are_stable_and_spread(self):
        self.assertEqual(game.judge_by_rules("Selamat pagi"), game.judge_by_rules("selamat pagi!"))
        levels = [game.judge_by_rules(f"phrase number {n}")["level"] for n in range(400)]
        for level in game.LEVELS:
            self.assertGreater(levels.count(level), 15, level)

    def test_rules_block_obvious_swearing(self):
        for text in ("what the FUCK", "你个傻逼"):
            v = game.clean_verdict(game.judge_by_rules(text), text)
            self.assertFalse(v["appropriate"])
            self.assertEqual(v["level"], "hates")

    def test_clean_verdict_forces_inappropriate_to_hates(self):
        v = game.clean_verdict({"level": "loves", "appropriate": False, "remark": ""}, "x")
        self.assertEqual(v["level"], "hates")
        self.assertIn(v["remark"], game.CANNED["blocked"])

    def test_words_flag_marks_nonsense_but_never_hides_inappropriate(self):
        self.assertTrue(game.clean_verdict({"level": "likes"}, "x")["words"])
        self.assertFalse(game.clean_verdict({"level": "likes", "words": False}, "x")["words"])
        # 不合适的内容即使被判成“不像话”，也要走拒绝，不能走学舌
        self.assertTrue(game.clean_verdict({"level": "likes", "words": False, "appropriate": False}, "x")["words"])

    def test_repeated_syllables_count_as_noise_not_a_phrase(self):
        for text in ("Oh, oh, oh, oh.", "la la la", "啊啊啊啊", "mmmm", "Ha ha ha!"):
            self.assertTrue(game.looks_like_noise(text), text)
        for text in ("bye bye", "谢谢", "I love bubble tea so much.", "妈妈", "no no", "こんにちは", ""):
            self.assertFalse(game.looks_like_noise(text), text)

    def test_clean_verdict_tolerates_junk(self):
        v = game.clean_verdict({"level": "adores"}, "x")
        self.assertEqual(v["level"], "meh")
        self.assertTrue(v["remark"])


class Passphrase(unittest.TestCase):
    def setUp(self):
        self.now = 1000.0
        self.wake = game.Wake(["hello builder", "你好拼图"], seconds=45, clock=lambda: self.now)

    def test_hallo_and_hello_both_wake_it(self):
        # Whisper 分不清 hallo 和 hello，所以两种写法都要算对
        for text in ("Hallo", "hello!", "Hallo, hallo", "Hello there"):
            self.assertTrue(game.matches_passphrase(text, ["hallo", "hello"]), text)
        for text in ("help", "yellow", "", "good morning"):
            self.assertFalse(game.matches_passphrase(text, ["hallo", "hello"]), text)

    def test_once_awake_the_passphrase_is_just_another_phrase(self):
        # 暗号是 hello 这样的常用词时，醒着的玩偶要能照常学“hello”，不能当成又在叫它
        wake = game.Wake(["hallo", "hello"], seconds=45, clock=lambda: self.now)
        self.assertEqual(wake.hear("Hello!"), "woke")
        self.assertEqual(wake.hear("Hello, how are you?"), "open")

    def test_matches_despite_punctuation_small_errors_and_extra_words(self):
        for text in ("Hello, Builder!", "hello builders", "Hallo builder.", "um hello builder please", "你好，拼图！"):
            self.assertTrue(game.matches_passphrase(text, self.wake.phrases), text)

    def test_does_not_match_other_things(self):
        for text in ("", "hello", "good morning", "I love bubble tea", "builder", "你好"):
            self.assertFalse(game.matches_passphrase(text, self.wake.phrases), text)

    def test_asleep_until_the_passphrase_then_awake(self):
        self.assertFalse(self.wake.awake())
        self.assertEqual(self.wake.hear("I love pizza"), "locked")
        self.assertFalse(self.wake.awake())
        self.assertEqual(self.wake.hear("Hello builder!"), "woke")
        self.assertTrue(self.wake.awake())
        self.assertEqual(self.wake.hear("I love pizza"), "open")
        self.assertEqual(self.wake.hear("hello builder"), "open")

    def test_falls_asleep_again_when_left_alone_and_each_phrase_keeps_it_up(self):
        self.wake.hear("hello builder")
        self.now += 40
        self.assertEqual(self.wake.hear("bonjour"), "open")
        self.now += 40
        self.assertTrue(self.wake.awake())
        self.assertEqual(self.wake.info()["awake_left"], 5)
        self.now += 6
        self.assertFalse(self.wake.awake())
        self.assertEqual(self.wake.hear("bonjour"), "locked")

    def test_no_passphrase_means_always_awake(self):
        wake = game.Wake([], clock=lambda: self.now)
        self.assertTrue(wake.awake())
        self.assertEqual(wake.hear("anything"), "open")
        self.assertEqual(wake.info()["passphrase"], "")

    def test_passphrase_file_skips_comments_and_blank_lines(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "p.txt")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("# 说明\n\nhello builder\n  你好拼图  \n")
            self.assertEqual(game.load_passphrases(path), ["hello builder", "你好拼图"])
        self.assertEqual(game.load_passphrases(os.path.join(folder, "missing.txt")), [])


class Speech(unittest.TestCase):
    def plan(self, level, **extra):
        v = verdict(level, **{k: extra[k] for k in ("appropriate", "remark") if k in extra})
        outcome = {"known": extra.get("known", False), "new_language": extra.get("new_language", False)}
        return game.plan_speech("hola", v, outcome)

    def test_loves_repeats_two_or_three_times_then_remarks(self):
        lines = self.plan("loves", remark="Again! Again!")
        phrases = [l for l in lines if l["kind"] == "phrase"]
        self.assertIn(len(phrases), (2, 3))
        self.assertEqual(lines[-1], {"kind": "remark", "text": "Again! Again!"})

    def test_likes_says_it_once(self):
        self.assertEqual(self.plan("likes", remark=""), [{"kind": "phrase", "text": "hola"}])

    def test_hates_mimics_mockingly_then_refuses(self):
        lines = self.plan("hates", remark="Not saying that! Hehe")
        self.assertEqual(lines[0], {"kind": "phrase", "text": "hola", "mock": True})
        self.assertEqual(lines[-1]["text"], "Not saying that! Hehe")

    def test_inappropriate_only_refuses(self):
        lines = self.plan("hates", appropriate=False, remark="Nope!")
        self.assertEqual(lines, [{"kind": "remark", "text": "Nope!"}])

    def test_new_language_adds_a_celebration(self):
        lines = self.plan("likes", remark="", new_language=True)
        self.assertTrue(lines[-1].get("celebrate"))


if __name__ == "__main__":
    unittest.main()
