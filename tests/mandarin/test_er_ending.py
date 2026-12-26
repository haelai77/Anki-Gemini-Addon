import unittest

from gemini_chinese_tutor.mandarin.er_ending import ErEnding


class NorthernEr(unittest.TestCase):
    def test_it_is_taken_off(self):
        for north, south in (
            ("我想休息一会儿。", "我想休息一会。"),
            ("快点儿，还有一点儿牛奶。", "快点，还有一点牛奶。"),
            ("你在哪儿？我在这儿，他在那儿。", "你在哪里？我在这里，他在那里。"),
            ("我们去公园玩儿。", "我们去公园玩。"),
        ):
            self.assertEqual(ErEnding.remove(north), south)

    def test_children_stay(self):
        for text in ("我儿子和女儿都是儿童。", "我这儿子很高。", "那儿童节呢？", "婴儿"):
            self.assertEqual(ErEnding.remove(text), text)

    def test_the_word_on_the_card_stays(self):
        text = "等一会儿，我在这儿。"
        self.assertEqual(ErEnding.remove(text, "一会儿"), "等一会儿，我在这里。")
        self.assertEqual(ErEnding.remove(text, "等"), "等一会，我在这里。")

    def test_the_readings_follow(self):
        passage = {
            "chinese": "我得休息一会儿。",
            "readings": [["我得休", "得", "děi"], ["一会儿", "会", "huì"], ["会儿", "儿", "er"]],
        }
        self.assertTrue(ErEnding.remove_from(passage, "休息"))
        self.assertEqual(passage["chinese"], "我得休息一会。")
        self.assertEqual(passage["readings"], [["我得休", "得", "děi"], ["一会", "会", "huì"]])
        self.assertFalse(ErEnding.remove_from(passage, "休息"))

    def test_a_text_without_readings(self):
        passage = {"chinese": "你在哪儿？"}
        self.assertTrue(ErEnding.remove_from(passage, "在"))
        self.assertEqual(passage["chinese"], "你在哪里？")

    def test_the_longer_form(self):
        words = ("一会", "有点", "玩", "哪里", "点", "会", "公园")
        longer = ["一会儿", "有点儿", "玩儿", "哪儿", "", "", ""]
        self.assertEqual([ErEnding.longer_form(word) for word in words], longer)


if __name__ == "__main__":
    unittest.main()
