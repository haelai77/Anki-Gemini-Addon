import json
import unittest

from gemini_chinese_tutor.practice.feedback import Feedback
from gemini_chinese_tutor.practice.practice_session import PracticeSession, is_waiting_for_you
from tests.dictionaries import CANTONESE, MANDARIN


def text():
    return {"english": "I bought a book.", "chinese": "我买了一本书。", "readings": []}


def come_back(passage, today):
    """Open the text again, after it has been saved to its file."""
    session = PracticeSession(1, "书", "book", json.loads(json.dumps(passage)))
    session.resume(today, MANDARIN, CANTONESE)
    return session


class YourWork(unittest.TestCase):
    def setUp(self):
        self.passage = text()
        self.session = PracticeSession(1, "书", "book", self.passage)

    def test_a_half_typed_answer_is_there_the_same_day_but_hints_are_hidden(self):
        self.session.answer, self.session.hints = "我买", 1
        self.session.keep(today=5)
        back = come_back(self.passage, 5)
        self.assertEqual((back.answer, back.hints, back.feedback), ("我买", 0, None))

    def test_an_answer_you_are_in_the_middle_of_keeps_its_text(self):
        self.assertFalse(self.session.is_unfinished)
        self.session.answer = "我买"
        self.session.keep(5)
        self.assertTrue(self.session.is_unfinished)
        self.assertTrue(is_waiting_for_you(self.passage, 5))
        self.assertFalse(is_waiting_for_you(self.passage, 6))
        self.session.revealed = True
        self.session.keep(5)
        self.assertFalse(self.session.is_unfinished)
        self.assertFalse(is_waiting_for_you(self.passage, 5))

    def test_once_marked_it_is_finished_until_you_type_on(self):
        self.mark("我买书。")
        self.assertFalse(self.session.is_unfinished)
        self.session.answer = "我买了书。"
        self.assertTrue(self.session.is_unfinished)

    def test_corrections_too_even_if_you_typed_on(self):
        reply = {"verdict": "incorrect", "corrected": "我买了一本书。", "model": "m"}
        self.session.feedback = Feedback("我买书。", reply, self.passage, MANDARIN, CANTONESE)
        self.session.answer = "我买了书。"
        self.session.keep(5)
        back = come_back(self.passage, 5)
        self.assertEqual(back.answer, "我买了书。")
        self.assertEqual(back.feedback.to_page(), self.session.feedback.to_page())

    def test_once_marked_you_can_try_again(self):
        self.mark("我买书。")
        self.session.keep(5)
        back = come_back(self.passage, 5)
        self.assertEqual((back.answer, back.feedback, back.has_earlier), ("", None, True))
        back.show_work(MANDARIN, CANTONESE)
        self.assertEqual((back.answer, back.feedback.verdict), ("我买书。", "incorrect"))

    def test_marks_you_have_not_seen_are_shown_once(self):
        self.mark("我买书。")
        self.session.keep(5)
        self.passage["work"]["unseen"] = True
        back = come_back(self.passage, 5)
        self.assertTrue(back.feedback)
        self.assertFalse(come_back(back.passage, 5).feedback)

    def test_an_answer_that_waits_to_be_marked_stays(self):
        self.session.answer, self.session.revealed = "我买书。", True
        self.session.keep(5)
        self.assertEqual(come_back(self.passage, 5).answer, "")
        self.session.resume(5, MANDARIN, CANTONESE, is_waiting=True)
        self.assertEqual(self.session.answer, "我买书。")

    def test_afresh_keeps_the_last_answer(self):
        self.mark("我买书。")
        self.session.hints = 2
        self.session.keep(5)
        again = self.session.afresh()
        self.assertEqual((again.answer, again.hints, again.feedback), ("", 0, None))
        self.assertTrue(again.has_earlier)
        self.assertFalse(PracticeSession(1, "书", "book", text()).afresh().has_earlier)

    def mark(self, answer):
        reply = {"verdict": "incorrect", "corrected": "我买了一本书。", "model": "m"}
        self.session.answer = answer
        self.session.feedback = Feedback(answer, reply, self.passage, MANDARIN, CANTONESE)

    def test_another_day_starts_empty_but_can_show_it(self):
        self.session.answer, self.session.revealed = "我买", True
        self.session.keep(5)
        back = come_back(self.passage, 6)
        self.assertEqual((back.answer, back.revealed, back.has_earlier), ("", False, True))
        back.revealed = True
        back.keep(6)  # looking at the model answer doesn't lose the old one
        self.assertEqual(back.passage["work"]["answer"], "我买")
        back.show_work(MANDARIN, CANTONESE)
        self.assertEqual((back.answer, back.has_earlier), ("我买", False))

    def test_the_model_answer_is_hidden_when_you_come_back(self):
        self.session.revealed = True
        self.session.keep(5)
        self.assertFalse(come_back(self.passage, 5).shows_model_answer)

    def test_what_you_typed_stays_if_you_hid_the_model_answer_again(self):
        self.session.answer, self.session.revealed = "我买", True
        self.session.keep(5)
        self.session.revealed = False
        self.session.keep(5)
        back = come_back(self.passage, 5)
        self.assertEqual((back.answer, back.shows_model_answer), ("我买", False))

    def test_nothing_to_show_if_you_typed_nothing(self):
        self.session.revealed = True
        self.session.keep(5)
        self.assertFalse(come_back(self.passage, 6).has_earlier)

    def test_a_text_from_before_this_was_kept(self):
        back = come_back(text(), 5)
        self.assertEqual((back.answer, back.has_earlier), ("", False))

    def test_started_once_you_do_something(self):
        self.assertFalse(self.session.is_started)
        for name, value in (("answer", "我"), ("hints", 1), ("revealed", True)):
            session = PracticeSession(1, "书", "book", self.passage)
            setattr(session, name, value)
            self.assertTrue(session.is_started, name)
        self.assertFalse(PracticeSession(1, "书", "book", answer="我").is_started)


if __name__ == "__main__":
    unittest.main()
