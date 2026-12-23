import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from gemini_chinese_tutor.compare import changes, match_fixes, same_sentence
from gemini_chinese_tutor.pinyin_tools import ruby_html


class Compare(unittest.TestCase):
    def test_same_sentence(self):
        self.assertTrue(same_sentence("你好 我很好", "你好，我很好。"))
        self.assertFalse(same_sentence("你好", "您好"))

    def test_changes(self):
        for before, after, new, dropped in (
            ("我是很好", "我很好。", [], {1: "是"}),  # an extra word
            ("我去过了", "我去过。", [], {3: "了"}),  # at the end, where a full stop appears
            ("我去学校", "我去了学校", [(2, 3)], {}),  # a missing word
            ("我看书", "我读书", [(1, 2)], {1: "看"}),  # a wrong word
            ("我很好", "我很好！", [], {}),  # punctuation only
            ("桌子有杯子", "桌子上有一个杯子", [(2, 3), (4, 6)], {}),  # 有 was right
            ("下雨了我不去", "下雨了，他不去", [(4, 5)], {4: "我"}),  # after the comma
            ("我喜欢coffee。", "我喜欢咖啡。", [(3, 5)], {3: "coffee"}),  # an English word
            ("我喜欢ice cream。", "我喜欢冰淇淋。", [(3, 6)], {3: "ice cream"}),
            ("我有coffee, tea", "我有咖啡和茶", [(2, 6)], {2: "coffee, tea"}),
        ):
            with self.subTest(before):
                self.assertEqual(changes(before, after), (new, dropped))

    def test_undoes_changes_to_what_was_right(self):
        you = "昨天我去了书店。 我买了一本书。 我很喜欢这个书。"
        gemini = "昨天我去了书店，买了一本好书，我很喜欢这本书。"
        model = "我昨天去了书店。我买了一本好书。我很喜欢这本书。"
        fixes = [("一本书", "一本好书"), ("这个书", "这本书")]
        kept = match_fixes(you, gemini, fixes, model)
        self.assertEqual(kept, "昨天我去了书店。我买了一本好书，我很喜欢这本书。")
        self.assertEqual(list(changes(you, kept)[1].values()), ["个"])  # and not 我

    def test_keeps_real_corrections_missing_from_the_list(self):
        for you, gemini, fixes, model in (
            ("我借给他一本书", "我向他借了一本书", [("给", "向")], "我跟他借了一本书。"),
            ("我昨天没去上班了", "我昨天没去上班", [], "我昨天没去上班。"),
            ("我喜欢it。", "我喜欢它。", [], "我喜欢。"),
            # A whole sentence was missing, and Gemini wrote "(nothing)" as what you wrote.
            ("我买了桌子。", "我买了桌子。我很高兴。", [("（无）", "我很高兴。")], "我买了桌子。我很高兴。"),
            ("我很高兴。", "我买了桌子。我很高兴。", [], "我买了桌子。我很高兴。"),
        ):
            with self.subTest(you):
                self.assertEqual(match_fixes(you, gemini, fixes, model), gemini)

    def test_makes_a_listed_fix_that_gemini_forgot(self):
        fixes = [("放书在桌子上", "把书放在桌子上"), ("学习在这里", "在这里学习")]
        kept = match_fixes(
            "我放书在桌子上。我学习在这里。", "我把书放在桌子上。我学习在这里。", fixes, "没有"
        )
        self.assertEqual(kept, "我把书放在桌子上。我在这里学习。")

    def test_dropped_words_are_shown_without_changing_the_pinyin(self):
        self.assertEqual(
            ruby_html("我很好。", dropped={1: "是"}).replace("<del>是</del>", ""),
            ruby_html("我很好。"),
        )
        self.assertTrue(ruby_html("我去", dropped={2: "了"}).endswith("<del>了</del>"))
        self.assertTrue(
            ruby_html("我去", dropped={2: "ice cream, tea了吧"}).endswith(
                "<del>ice cream</del><del>tea</del><del>了</del><del>吧</del>"
            )
        )


if __name__ == "__main__":
    unittest.main()
