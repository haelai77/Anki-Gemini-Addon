import unittest

from tests.dictionaries import MANDARIN

look_up = MANDARIN.lookup.look_up
look_up_word = MANDARIN.lookup.look_up_word


class Hover(unittest.TestCase):
    def test_whole_word_and_reading_in_context(self):
        for text, index, word, pinyin, meaning in [
            ("我后悔了", 2, "后悔", "hòu huǐ", "to regret"),
            ("他会来", 1, "会", "huì", "can"),
            ("会计很忙", 0, "会计", "kuài jì", "accountant"),
            ("孩子长大了", 2, "长大", "zhǎng dà", "to grow up"),
            ("头发很长", 3, "长", "cháng", "long"),
            ("你好，A 我", 5, "我", "wǒ", "I; me"),
        ]:
            with self.subTest(text):
                info = look_up(text, index)
                self.assertEqual((info["word"], info["pinyin"]), (word, pinyin))
                self.assertTrue(info["meaning"].startswith(meaning), info["meaning"])

    def test_every_reading_is_described_alike(self):
        info = look_up("那片叶子落。", 4)
        self.assertFalse(info["sure"])
        self.assertEqual([r["pinyin"] for r in (info, *info["others"])], ["luò", "là"])
        for reading in (info, *info["others"]):
            self.assertTrue(reading["meaning"].startswith(reading["brief"].split("; …")[0]))
        self.assertIn("leave behind", info["others"][0]["brief"])

    def test_most_common_reading(self):
        for text, index, common in (
            ("那片叶子落。", 4, ["luò"]),
            ("我把手机落在家里了", 4, ["luò"]),  # là here, but luò elsewhere
            ("他长得很高", 1, []),  # cháng and zhǎng are both common
        ):
            with self.subTest(text):
                info = look_up(text, index)
                readings = (info, *info["others"])
                self.assertEqual([r["pinyin"] for r in readings if r["common"]], common)

    def test_long_meanings_end_after_a_whole_word(self):
        shorten = MANDARIN.cedict.shorten
        self.assertEqual(shorten("to fall; to drop", 12), "to fall; …")
        self.assertEqual(shorten("used after a verb", 14), "used after a …")

    def test_variants(self):
        info = look_up("在那边呆了很久", 3)
        self.assertEqual(
            (info["pinyin"], info["meaning"]),
            ("dāi", "foolish; stupid; expressionless; blank; to stay (same as 待)"),
        )
        self.assertNotIn("嗬", look_up("喝", 0)["meaning"])  # a rare variant

    def test_not_chinese(self):
        self.assertIsNone(look_up("abc。", 3))
        self.assertIsNone(look_up("我", 9))


class WordInASentence(unittest.TestCase):
    def test_everyday_words_get_their_everyday_reading_and_meaning(self):
        for text, word, pinyin, meaning in (
            ("他不是老师。", "不是", "bù shì", "is not"),
            ("我想买东西。", "东西", "dōng xi", "thing"),
            ("请告诉我。", "告诉", "gào su", "to tell"),
            ("这个多少钱？", "多少", "duō shao", "how much"),
            ("他讲了一个故事。", "故事", "gù shi", "story"),
            ("他的妻子很忙。", "妻子", "qī zi", "wife"),
            ("这个地方很大。", "地方", "dì fang", "place"),
            ("苹果很便宜。", "便宜", "pián yi", "cheap"),
            ("这有什么好处？", "好处", "hǎo chù", "benefit"),
        ):
            with self.subTest(word):
                info = look_up_word(text, word)
                self.assertEqual((info["pinyin"], info["sure"]), (pinyin, True))
                self.assertIn(meaning, info["meaning"])
