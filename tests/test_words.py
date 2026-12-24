import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parents[1]))
from gemini_chinese_tutor.dictionary import look_up
from gemini_chinese_tutor.known_words import is_known, new_words
from gemini_chinese_tutor.passages import Passages


class Hover(unittest.TestCase):
    def test_whole_word_and_reading_in_context(self):
        for text, index, word, pinyin, meaning in [
            ("我后悔了", 2, "后悔", "hòu huǐ", "to regret"),
            ("他会来", 1, "会", "huì", "can"),
            ("会计很忙", 0, "会计", "kuài jì", "accountant"),
            ("孩子长大了", 2, "长大", "zhǎng dà", "to grow up"),
            ("头发很长", 3, "长", "cháng", "long"),
            ("你好，A 我", 5, "我", "wǒ", "I; me"),
        ]:
            with self.subTest(text):
                info = look_up(text, index)
                self.assertEqual((info["word"], info["pinyin"]), (word, pinyin))
                self.assertTrue(info["meaning"].startswith(meaning), info["meaning"])

    def test_not_chinese(self):
        self.assertIsNone(look_up("abc。", 3))
        self.assertIsNone(look_up("我", 9))


class NewWords(unittest.TestCase):
    known = set("今天 天气 很 好 去 看 次 如果 机会 会".split())

    def test_flags_only_unstudied(self):
        self.assertEqual(new_words("今天天气很好，我去看看。", self.known), [])
        self.assertEqual(
            new_words("这是一次难得的机会，如果你不去，会后悔的。", self.known), ["难得", "后悔"]
        )


class Saved(unittest.TestCase):
    def test_kept_between_sessions(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "user_files" / "p.json"
            for i in range(7):
                Passages(file).add(1, {"english": str(i), "chinese": "好"})
            kept = [p["english"] for p in Passages(file).all(1)]
        self.assertEqual(kept, ["2", "3", "4", "5", "6"])


    def test_a_locked_file_does_not_lose_the_text(self):
        with tempfile.TemporaryDirectory() as folder:
            passages = Passages(Path(folder) / "user_files" / "p.json")
            with mock.patch.object(Path, "replace", side_effect=PermissionError):
                passages.add(1, {"english": "a", "chinese": "好"})
            self.assertEqual(len(passages.all(1)), 1)
            passages.add(1, {"english": "b", "chinese": "好"})
            self.assertEqual(len(Passages(passages.file).all(1)), 2)


class PlainCombinations(unittest.TestCase):
    def test_not_flagged_as_new(self):
        known = {"还", "给", "进", "去", "星期", "忘记", "马", "帮忙"}
        for word in ("还给", "进去", "星期五", "周五", "忘", "帮"):
            self.assertTrue(is_known(word, known), word)
        for word in ("马上", "忙", "记"):
            self.assertFalse(is_known(word, known), word)

    def test_words_split_in_the_wrong_place(self):
        self.assertEqual(new_words("我买了一个新手机", {"我", "买", "新", "手机"}), [])
        self.assertEqual(new_words("他是新手", {"他", "新", "手机"}), ["新手"])


if __name__ == "__main__":
    unittest.main()
