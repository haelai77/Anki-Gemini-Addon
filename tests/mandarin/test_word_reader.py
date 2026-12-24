import unittest

from gemini_chinese_tutor.mandarin.pinyin_rules import PinyinRules
from tests.dictionaries import MANDARIN


class WholeDictionary(unittest.TestCase):
    def test_agrees_with_the_dictionary(self):
        """Every CC-CEDICT word with a single reading: what we call certain must be that reading."""
        by_hand = {**PinyinRules.OVERRIDES, **PinyinRules.EVERYDAY, **PinyinRules.SAGES}
        wrong, checked = [], 0
        only_reading, read = MANDARIN.cedict.only_reading, MANDARIN.word_reader.read
        for word in MANDARIN.cedict.entries:
            only = only_reading(word) if len(word) > 1 and word not in by_hand else None
            if not only or len(only) != len(word):
                continue
            checked += 1
            wrong += [
                (word, char, shown, listed)
                for char, (shown, sure), listed in zip(word, read(word, "", ""), only)
                if sure and shown != listed and char not in "一不儿"
            ]
        self.assertGreater(checked, 80_000)
        self.assertEqual(wrong[:20], [])
