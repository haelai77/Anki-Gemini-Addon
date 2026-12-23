import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from gemini_chinese_tutor.hsk_level import highest_level, level_in


def cards(name, total, studied, start=0):
    return [(start + i, [name], i < studied) for i in range(total)]


class Level(unittest.TestCase):
    def test_names(self):
        for name, level in {
            "Mandarin::HSK3": 3,
            "hsk_4": 4,
            "HSK::HSK 1 mix::Read": 1,
            "HSK::HSK 3.0 2026 (From official list)::HSK 6 (5400 Words)": 6,
            "HSK 3.0 (2026) – HSK 2 Vocabulary": 2,
            "HSK 3.0": None,
            "HSK7-9": 7,
            "PLECO": None,
        }.items():
            with self.subTest(name):
                self.assertEqual(level_in(name), level)

    def test_highest_level_really_started(self):
        lists = cards("HSK2", 150, 150) + cards("HSK3", 500, 204, 1000)
        self.assertEqual(highest_level(lists + cards("HSK5", 1600, 25, 5000)), 3)

    def test_one_stray_word_is_not_a_level(self):
        self.assertEqual(highest_level(cards("HSK1", 149, 149) + cards("HSK6", 1, 1, 900)), 1)

    def test_two_decks_of_one_note_count_once(self):
        self.assertIsNone(highest_level(cards("HSK4", 15, 15) + cards("HSK4", 15, 15)))

    def test_nothing_to_go_on(self):
        self.assertIsNone(highest_level(cards("PLECO", 100, 100)))


if __name__ == "__main__":
    unittest.main()
