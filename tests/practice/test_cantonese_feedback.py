import unittest

from gemini_chinese_tutor.practice.feedback import Feedback
from tests.dictionaries import CANTONESE, MANDARIN

PASSAGE = {"english": "He is in the shop.", "chinese": "他在店里。", "cantonese": "佢喺舖頭裏面。"}


def feedback(answer, **reply):
    reply = {"verdict": "minor_issues", "mistakes": [], "is_cantonese": True, **reply}
    return Feedback(answer, reply, PASSAGE, MANDARIN, CANTONESE)


class AnswersInCantonese(unittest.TestCase):
    def test_corrections_have_jyutping(self):
        mistake = {"wrote": "在", "better": "喺", "why": "Use 喺."}
        page = feedback("佢在舖頭。", corrected="佢喺舖頭。", mistakes=[mistake]).to_page()
        self.assertTrue(page["cantonese"])
        self.assertIn("喺<rt>hai2</rt>", page["marked_html"])
        self.assertIn("<del>在</del>", page["marked_html"])

    def test_simplified_characters_stay_simplified_and_are_no_mistake(self):
        answer = "我钟意呢个车。"
        mistake = {"wrote": "呢個車", "better": "呢架車", "why": "車 takes 架."}
        page = feedback(answer, corrected="我鍾意呢架車。", mistakes=[mistake]).to_page()
        self.assertEqual(page["answer"], answer)
        self.assertEqual(page["mistakes"][0]["better_html"], "呢架车")
        self.assertIn("车<rt>ce1</rt>", page["marked_html"])
        self.assertEqual(page["marked_html"].count("<del>"), 1)

    def test_another_way_to_write_a_character_is_no_correction(self):
        same = feedback("我鐘意佢。", corrected="我鍾意佢。", mistakes=[{"wrote": "鐘", "better": "鍾"}])
        self.assertEqual(same.verdict, "correct")

    def test_nor_is_a_character_that_only_sounds_the_same(self):
        spelling = [{"wrote": "我地", "better": "我哋"}, {"wrote": "黎", "better": "嚟"}]
        order = {"wrote": "舖頭喺", "better": "喺舖頭"}
        page = feedback("我地舖頭喺黎。", corrected="我哋喺舖頭嚟。", mistakes=[*spelling, order])
        self.assertEqual([m["wrote_html"] for m in page.to_page()["mistakes"]], ["舖頭喺"])
        self.assertNotIn("地", page.to_page()["marked_html"])

    def test_the_voice_gets_traditional_characters(self):
        marked = feedback("佢有架车。", verdict="correct")
        self.assertIn("车<rt>ce1</rt>", marked.to_page()["marked_html"])  # but you see what you typed
        self.assertEqual(marked.to_say("marked"), ("佢有架車。", []))
        corrected = feedback("佢在舖頭。", corrected="佢喺舖頭。").to_say("marked")
        self.assertEqual(corrected, ("佢喺舖頭。", []))

    def test_mandarin_is_marked_as_before(self):
        page = Feedback("他在店里。", {"verdict": "correct"}, PASSAGE, MANDARIN, CANTONESE).to_page()
        self.assertFalse(page["cantonese"])
        self.assertIn("他<rt>tā</rt>", page["marked_html"])
