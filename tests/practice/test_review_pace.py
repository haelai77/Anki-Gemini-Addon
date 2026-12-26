import unittest

from gemini_chinese_tutor.practice.review_pace import QUICK_SECONDS, ReviewPace


class Pace(unittest.TestCase):
    def setUp(self):
        self.now = 1000.0
        self.pace = ReviewPace(clock=lambda: self.now)

    def spend(self, *seconds):
        """Look at a card for each of these times, then go to the next one."""
        for time in seconds:
            self.pace.next_card()
            self.now += time
        self.pace.next_card()

    def test_quick_after_three_quick_cards(self):
        self.spend(4, 4)
        self.assertFalse(self.pace.is_quick)
        self.now += 4
        self.pace.next_card()
        self.assertTrue(self.pace.is_quick)

    def test_a_slow_card_starts_the_count_again(self):
        self.spend(4, 4, QUICK_SECONDS, 4, 4)
        self.assertFalse(self.pace.is_quick)

    def test_a_slow_card_ends_a_quick_run(self):
        self.spend(4, 4, 4, 4)
        self.assertTrue(self.pace.is_quick)
        self.now += 60
        self.pace.next_card()
        self.assertFalse(self.pace.is_quick)

    def test_staying_counts_from_the_card_on_screen(self):
        self.assertFalse(self.pace.has_stayed)
        self.spend(4, 4, 4)
        self.now += QUICK_SECONDS - 1
        self.assertFalse(self.pace.has_stayed)
        self.now += 1
        self.assertTrue(self.pace.has_stayed)

    def test_slowing_down(self):
        self.spend(4, 4, 4)
        self.pace.slow_down()
        self.assertFalse(self.pace.is_quick)
