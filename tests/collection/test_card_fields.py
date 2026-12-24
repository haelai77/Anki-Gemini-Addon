import unittest

from gemini_chinese_tutor.collection.field_detector import FieldDetector
from tests.collection.example_words import WORDS
from tests.dictionaries import FIELD_READER, MANDARIN

guess = FieldDetector(MANDARIN.cedict, FIELD_READER).guess


class YourChoice(unittest.TestCase):
    def test_choosing_a_word_does_not_let_in_japanese_cards(self):
        notes, japanese = [[w[0], w[3]] for w in WORDS], ["電車", "でんしゃ"]
        chosen = guess(("Front", "Back"), notes).with_choice("Front", None)
        self.assertEqual(chosen.read(japanese), ("", ""))
        self.assertTrue(chosen.is_other_language(japanese))
        self.assertFalse(chosen.is_other_language(notes[0]))
        self.assertEqual(guess(("Front", "Back"), notes).with_choice("Front", None, True).read(japanese)[0], "電車")

    def test_your_choice_wins(self):
        names, notes = ("Front", "Back", "Extra"), [[w[0], w[3], w[1]] for w in WORDS]
        found = guess(names, notes)
        self.assertEqual(found.with_choice("Extra", None).read(notes[0]), ("學習", "to study"))
        self.assertEqual(found.with_choice("Front", "").read(notes[0]), ("学习", ""))
        self.assertEqual(found.with_choice("Renamed", None), found)

    def test_your_choice_keeps_the_others_as_a_fallback(self):
        notes = [[w[0], w[3]] for w in WORDS[:5]] + [[w[3], w[0]] for w in WORDS[5:]]
        found = guess(("Front", "Back"), notes).with_choice("Front", None)
        self.assertEqual([found.read(n)[0] for n in notes], [w[0] for w in WORDS])


class Options(unittest.TestCase):
    def test_words_to_choose_from(self):
        names = ("Word", "Same", "Pinyin", "Synonym", "Meaning", "Sound", "Example")
        card = ["老师", "老师", "lǎo shī", "教师", "teacher", "[sound:老师.mp3]", "老师来了。<br>The teacher is here."]
        words, meanings = guess(names, [card]).options(card)
        self.assertEqual(
            words, [["Word", "老师", True], ["Synonym", "教师", False], ["Example", "老师来了", False]]
        )
        self.assertEqual(
            meanings, [["Meaning", "teacher", True], ["Example", "The teacher is here", False]]
        )

    def test_what_is_in_use_is_always_among_the_choices(self):
        for card in (
            ["synonym 老师; 教师", "teacher"],
            ["学习", "(v.) to study; to learn (a skill)"],
            ["学习", "to study<br>我在学校学习。"],
            ["学习 - to study", ""],
            ["to study", "学习 xué xí"],
        ):
            with self.subTest(card):
                found = guess(("Front", "Back"), [card])
                words, meanings = found.options(card)
                self.assertEqual([w[1] for w in words if w[2]], [found.read(card)[0]])
                self.assertEqual(len([m for m in meanings if m[2]]), 1)
