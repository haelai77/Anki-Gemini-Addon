import unittest

from gemini_chinese_tutor.mandarin.pinyin_rules import PinyinRules


class Tables(unittest.TestCase):
    def test_chosen_readings_fit_the_word(self):
        for word, reading in {**PinyinRules.OVERRIDES, **PinyinRules.EVERYDAY}.items():
            self.assertEqual(len(word), len(reading.split()), word)
