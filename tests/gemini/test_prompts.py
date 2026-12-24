import unittest

from gemini_chinese_tutor.gemini.prompts import READINGS
from tests.dictionaries import MANDARIN


class ReadingsTable(unittest.TestCase):
    def test_the_table_only_offers_readings_the_dictionary_has(self):
        for line in READINGS.splitlines()[4:]:
            char, rest = line.split(" ", 1)
            listed = {r for r, _ in MANDARIN.cedict.entries[char]}
            offered = {part.split(":")[0].strip() for part in rest.split(";")}
            with self.subTest(char):
                self.assertGreaterEqual(len(offered), 2)
                self.assertLessEqual(offered, listed)
