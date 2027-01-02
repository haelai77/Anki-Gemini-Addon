import unittest

from gemini_chinese_tutor.practice.feedback import Feedback
from tests.dictionaries import CANTONESE, MANDARIN

PASSAGE = {"english": "I bought a book.", "chinese": "我买了一本书。", "readings": []}


def page(answer, **reply):
    return Feedback(answer, reply, PASSAGE, MANDARIN, CANTONESE).to_page()


class Verdict(unittest.TestCase):
    def test_correct_is_not_said_while_a_mistake_is_listed(self):
        mistake = {"wrote": "一个书", "better": "一本书", "why": "Books take 本 (běn)."}
        shown = page("我买了一个书。", verdict="correct", mistakes=[mistake], corrected="我买了一本书。")
        self.assertEqual((shown["verdict"], shown["label"]), ("minor_issues", "Nearly right"))
        self.assertEqual(shown["mistakes"][0]["why_html"], "Books take 本.")
        self.assertIn('class="changed"', shown["marked_html"])
        self.assertIn("<del>个</del>", shown["marked_html"])

    def test_punctuation_alone_is_correct(self):
        mistake = {"wrote": "书", "better": "书。", "why": "Add a full stop."}
        shown = page("我买了一本书", verdict="incorrect", mistakes=[mistake], corrected="我买了一本书。")
        self.assertEqual((shown["verdict"], shown["mistakes"]), ("correct", []))
        self.assertNotIn("。", shown["marked_html"])  # as you typed it

    def test_a_correct_answer_is_shown_with_its_pinyin_and_nothing_marked(self):
        shown = page("我买了书。", verdict="correct", corrected="我买了一本书。")["marked_html"]
        self.assertIn("书<rt>shū</rt>", shown)
        self.assertNotIn("本", shown)
        self.assertNotIn("changed", shown)

    def test_a_mark_without_a_reason_says_so(self):
        self.assertTrue(page("我买了书。", verdict="incorrect", corrected="我买了书。")["unexplained"])

    def test_another_way_to_say_it_is_only_shown_if_it_is_new(self):
        self.assertEqual(page("我买了书。", verdict="correct", natural="我买了一本书")["natural_html"], "")
        self.assertIn("<ruby>", page("我买了书。", verdict="correct", natural="我买书了。")["natural_html"])

    def test_naturalness(self):
        def shown(**reply):
            return page("我买了书。", **{"verdict": "correct", "sounds": "买了 (mǎi le) is fine.", **reply})["naturalness"]

        self.assertEqual(
            shown(naturalness=5), {"score": 5, "label": "Native", "why_html": "买了 is fine."}
        )
        mistake = {"wrote": "书", "better": "一本书", "why": "One is missing."}
        wrong = shown(naturalness=5, verdict="incorrect", mistakes=[mistake], corrected="我买了一本书。")
        self.assertEqual(wrong["label"], "Natural")
        for unusable in (None, 0, 6, "4", 3.5):
            self.assertIsNone(shown(naturalness=unusable))
        self.assertIsNone(page("我买了书。", verdict="correct")["naturalness"])


if __name__ == "__main__":
    unittest.main()
