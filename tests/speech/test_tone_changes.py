import unittest

from gemini_chinese_tutor.speech.tone_changes import ToneChanges
from tests.dictionaries import MANDARIN


def spoken(text):
    return " ".join(filter(None, ToneChanges.spoken(MANDARIN.annotator.annotate(text))))


class Spoken(unittest.TestCase):
    def check(self, *cases):
        for text, expected in cases:
            with self.subTest(text):
                self.assertEqual(spoken(text), expected)

    def test_third_tones(self):
        self.check(
            ("你好！", "ni2 hao3"),
            ("我很好。", "wo3 hen2 hao3"),
            ("很好吃。", "hen2 hao3 chi1"),
            ("我想买两把雨伞。", "wo3 xiang2 mai3 liang2 ba3 yu2 san3"),
            ("你好，我是老师。", "ni2 hao3 wo3 shi4 lao3 shi1"),  # not across a comma
            ("我有两本小说。", "wo2 you3 liang2 ben2 xiao3 shuo1"),
        )

    def test_never_two_third_tones_side_by_side(self):
        for text in ("请你给我买五百把好雨伞。", "所以我也可以给你我的雨伞。", "展览馆里有几口古井。"):
            with self.subTest(text):
                tones = "".join(syllable[-1] for syllable in spoken(text).split())
                self.assertNotIn("33", tones)

    def test_bu(self):
        self.check(
            ("我不去。", "wo3 bu2 qu4"),
            ("我不想来。", "wo3 bu4 xiang3 lai2"),
            ("好不好？", "hao3 bu5 hao3"),
            ("不，我去。", "bu4 wo3 qu4"),
        )

    def test_yi(self):
        self.check(
            ("一个人", "yi2 ge4 ren2"),
            ("一起", "yi4 qi3"),
            ("一天", "yi4 tian1"),
            ("第一次", "di4 yi1 ci4"),
            ("十一点", "shi2 yi1 dian3"),
            ("一月", "yi1 yue4"),
            ("唯一的办法", "wei2 yi1 de5 ban4 fa3"),
            ("看一看", "kan4 yi5 kan4"),
        )

    def test_light_tones(self):
        self.check(("我们的孩子", "wo3 men5 de5 hai2 zi5"))
