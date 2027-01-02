import unittest

from tests.dictionaries import MANDARIN


class ModelPinyin(unittest.TestCase):
    def test_removed(self):
        for text, expected in {
            "Use 银行 (yín háng) here": "Use 银行 here",
            "银行（yínháng）": "银行",
            "Say nǐ hǎo 你好": "Say 你好",
            "The café is open": "The café is open",
            "的 (de) alone": "的 alone",
            "去银行（yin hang）吧": "去银行吧",
            "买了 (mǎi le) and 朋友（péng you）": "买了 and 朋友",
            "a friend (péng you) here": "a friend here",
            "一 (one) thing": "一 (one) thing",
            "Use 了 (completed action)": "Use 了 (completed action)",
        }.items():
            with self.subTest(text):
                self.assertEqual(MANDARIN.cleaner.clean(text), expected)
