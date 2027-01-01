import unittest

from gemini_chinese_tutor.gemini.prompts import (
    ONE_SENSE,
    ONE_STORY,
    READINGS,
    SOUTHERN,
    SOUTHERN_WORDS,
    WHOLE_CARD,
    feedback_prompt,
    passage_prompt,
)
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


class PassagePrompt(unittest.TestCase):
    @staticmethod
    def prompt(meaning="to order; a bit; point", sentences=3):
        return passage_prompt("点", meaning, ["我"], "known", 3, sentences, [], [], False)

    def test_asks_for_one_sense_of_a_word_with_several(self):
        self.assertIn("to order; a bit; point", self.prompt())
        self.assertIn(ONE_SENSE, self.prompt())
        self.assertNotIn(ONE_SENSE, self.prompt(meaning=""))

    def test_the_entire_card_is_marked_as_information(self):
        card = "<card>\nFront: 点\n</card>"
        self.assertIn(f"{WHOLE_CARD}\n{card}", self.prompt(meaning=card))
        self.assertNotIn(WHOLE_CARD, self.prompt())

    def test_only_several_sentences_must_belong_together(self):
        self.assertIn(ONE_STORY, self.prompt())
        self.assertNotIn(ONE_STORY, self.prompt(sentences=1))


class Southern(unittest.TestCase):
    def test_only_when_wanted(self):
        for wanted in (True, False):
            text = passage_prompt("点", "", ["我"], "known", 3, 3, [], [], False, wanted)
            marking = feedback_prompt("Hi.", "你好。", "你好", 3, wanted)
            self.assertEqual(SOUTHERN in text, wanted)
            self.assertEqual(SOUTHERN in marking, wanted)

    def test_the_dictionary_can_read_and_explain_every_southern_word(self):
        for word in SOUTHERN_WORDS:
            self.assertIn(word, MANDARIN.cedict.entries)
