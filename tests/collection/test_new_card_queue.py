import unittest

from gemini_chinese_tutor.collection.new_card_queue import NewCardQueue
from tests.collection.fake_collection import HSK4, HSK6, LEAVE, FakeCollection


class Front(unittest.TestCase):
    def test_front_is_before_the_other_new_cards_of_its_deck(self):
        other = (["树", "shù", "tree"], "", [(HSK6, 0, 0, 7), (HSK4, 0, 0, 3)])
        col = FakeCollection([LEAVE, other])
        self.assertEqual(NewCardQueue(col).front([1]), 6)
        self.assertEqual(NewCardQueue(FakeCollection([LEAVE])).front([1]), 0)

    def test_front_is_just_after_a_new_card_you_are_studying(self):
        same = FakeCollection([LEAVE, (["树", "shù", "tree"], "", [(HSK6, 0, 0, 7), (HSK4, 0, 0, 3)])])
        self.assertEqual(NewCardQueue(same).front([1], studying=2), 8)
        self.assertEqual(NewCardQueue(same).front([1], studying=3), 6)  # another deck
        same.gather = 1  # by position, across decks
        self.assertEqual(NewCardQueue(same).front([1], studying=3), 6)

    def test_a_card_you_review_does_not_hold_the_front(self):
        studied = (["树", "shù", "tree"], "", [(HSK6, 2, 2, 700), (HSK6, 0, 0, 7)])
        self.assertEqual(NewCardQueue(FakeCollection([LEAVE, studied])).front([1], studying=2), 6)
