import unittest

from gemini_chinese_tutor.collection.card_fields import CardFields
from gemini_chinese_tutor.collection.owned_card import OwnedCard
from gemini_chinese_tutor.collection.owned_card_finder import OwnedCardFinder
from tests.collection.fake_collection import FALL, HSK4, HSK6, LEAVE, OLD, FakeCollection
from tests.dictionaries import FIELD_READER

READINGS = ["là", "luò"]

for_reading = OwnedCard.for_reading
readings_in = OwnedCardFinder.readings_in


def find(notes, near="", word="落"):
    fields = CardFields(FIELD_READER, ("Hanzi", "Pinyin", "Meaning"), (0,), (2,))
    return OwnedCardFinder(lambda _: fields).find(FakeCollection(notes), word, READINGS, near)


class OwnedCards(unittest.TestCase):
    def test_each_reading_has_its_own_card(self):
        mine = find([FALL, LEAVE])
        self.assertEqual(for_reading(mine, "là", True).deck, HSK6)
        self.assertEqual(for_reading(mine, "luò", False).tags, ("HSK4",))

    def test_a_card_for_the_other_reading_does_not_count(self):
        self.assertIsNone(for_reading(find([FALL]), "là", True))

    def test_a_card_without_pinyin_counts_for_the_likely_reading_only(self):
        mine = find([(["落", "", "to fall"], "", [("Mine", 0, 0, 1)])])
        self.assertEqual(for_reading(mine, "là", True).deck, "Mine")
        self.assertIsNone(for_reading(mine, "luò", False))

    def test_other_words_and_sentences_do_not_count(self):
        self.assertEqual(find([(["落后", "luò hòu", "x"], "", [("A", 0, 0, 1)])]), [])
        self.assertEqual(find([(["树", "shù", "树叶落了"], "", [("A", 0, 0, 1)])]), [])

    def test_prefers_the_deck_you_are_studying(self):
        old = (["落", "luò", "to fall"], "HSK1", [(OLD, 0, 0, 1)])
        self.assertEqual(find([old, FALL], near="HSK::3.0::HSK 3")[0].deck, HSK4)

    def test_prefers_a_card_that_is_not_suspended(self):
        off = (["落", "luò", "to fall"], "HSK1", [(HSK4, 0, -1, 1)])
        found = find([off, FALL], near=HSK4)
        self.assertEqual([m.state for m in found], ["new", "suspended"])

    def test_one_name_for_cards_in_several_decks(self):
        both = [(HSK4 + "::Reading", 0, 0, 5), (HSK4 + "::Writing", 0, -1, 5)]
        (found,) = find([(["落", "luò", "to fall"], "leech HSK4", both)])
        self.assertEqual((found.deck, found.state, found.tags), (HSK4, "new", ("HSK4",)))
        self.assertEqual(len(found.new_cards), 1)

    def test_ways_of_writing_pinyin(self):
        for written, reading in (
            ("Jiàngluò", "jiàng luò"),
            ("jiang4 luo4", "jiàng luò"),
            ("jiàngluò (ㄐㄧㄤˋ)", "jiàng luò"),
            ("nu:3 er2", "nǚ ér"),
            ("lüe4", "lüè"),
            ("gui4", "guì"),
            ("liu2", "liú"),
        ):
            with self.subTest(written):
                self.assertEqual(readings_in([written, "x"], [reading, "ā"]), (reading,))

    def test_a_light_tone_may_be_written_in_full(self):
        both = ["dōng xi", "dōng xī"]
        self.assertEqual(readings_in(["dōngxī"], both), tuple(both))
        self.assertEqual(readings_in(["dìfāng"], ["dì fang", "dì fāng"])[0], "dì fang")
        self.assertEqual(readings_in(["hào"], ["hǎo", "hào"]), ("hào",))

    def test_a_card_with_two_readings(self):
        self.assertEqual(readings_in(["luò; là"], READINGS), ("là", "luò"))

    def test_a_card_for_a_third_reading_counts_for_neither(self):
        mine = find([(["落", "lào", "x"], "", [("A", 0, 0, 1)])])
        self.assertIsNone(for_reading(mine, "là", True))
        numbered = find([(["落", "luo4", "to fall"], "", [("A", 0, 0, 1)])])
        self.assertIsNone(for_reading(numbered, "là", True))
        self.assertTrue(for_reading(numbered, "luò", False))

    def test_other_tones_of_the_only_reading_still_count(self):
        self.assertIsNone(readings_in(["bú kèqi"], ["bù kè qi"]))

    def test_colours_and_several_words_in_the_field(self):
        coloured = ("<span>降</span><span>落</span>", "jiàng luò", "to land")
        self.assertTrue(find([(coloured, "", [("A", 0, 0, 1)])], word="降落"))
        self.assertTrue(find([(["掉/落", "diào/luò", "to fall"], "", [("A", 0, 0, 1)])]))

    def test_a_note_without_cards_is_skipped(self):
        self.assertEqual(find([(["落", "luò", "to fall"], "", [])]), [])
