import unittest

from gemini_chinese_tutor.collection.vocabulary import Vocabulary
from tests.dictionaries import MANDARIN


def new_words(text, known):
    return Vocabulary(MANDARIN.cedict, MANDARIN.annotator, known).new_words(text)


def is_known(word, known):
    return Vocabulary(MANDARIN.cedict, MANDARIN.annotator, known).is_known(word)


class NewWords(unittest.TestCase):
    known = set("今天 天气 很 好 去 看 次 如果 机会 会".split())

    def test_flags_only_unstudied(self):
        self.assertEqual(new_words("今天天气很好，我去看看。", self.known), [])
        self.assertEqual(
            new_words("这是一次难得的机会，如果你不去，会后悔的。", self.known), ["难得", "后悔"]
        )


class PlainCombinations(unittest.TestCase):
    def test_not_flagged_as_new(self):
        known = {"还", "给", "进", "去", "星期", "忘记", "马", "帮忙"}
        for word in ("还给", "进去", "星期五", "周五", "忘", "帮"):
            self.assertTrue(is_known(word, known), word)
        for word in ("马上", "忙", "记"):
            self.assertFalse(is_known(word, known), word)

    def test_without_the_northern_ending(self):
        known = {"一点儿", "一会儿", "玩儿"}
        for word in ("一点", "一会", "玩"):
            self.assertTrue(is_known(word, known), word)

    def test_words_split_in_the_wrong_place(self):
        self.assertEqual(new_words("我买了一个新手机", {"我", "买", "新", "手机"}), [])
        self.assertEqual(new_words("他是新手", {"他", "新", "手机"}), ["新手"])
