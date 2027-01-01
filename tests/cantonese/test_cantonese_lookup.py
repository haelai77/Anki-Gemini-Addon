import unittest

from tests.dictionaries import CANTONESE

look_up = CANTONESE.lookup.look_up


class LookUp(unittest.TestCase):
    def test_cantonese_word(self):
        found = look_up("佢哋喺屋企。", 0, False)
        self.assertEqual((found["word"], found["pinyin"]), ("佢哋", "keoi5 dei6"))
        self.assertIn("they", found["meaning"])

    def test_word_shared_with_mandarin(self):
        found = look_up("我鍾意飲茶同食蘋果", 7, True)
        self.assertEqual((found["word"], found["pinyin"]), ("苹果", "ping4 gwo2"))
        self.assertIn("apple", found["meaning"])

    def test_every_word_of_a_sentence(self):
        text = "佢哋喺屋企。好！"
        spans = CANTONESE.lookup.word_spans(text)
        self.assertEqual([text[start:end] for start, end in spans], ["佢哋", "喺", "屋企", "好"])

    def test_nothing_there(self):
        self.assertIsNone(look_up("好。", 1, False))
        self.assertIsNone(look_up("好", 5, False))
