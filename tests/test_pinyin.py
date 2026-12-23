import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from gemini_chinese_tutor import pinyin_tools as p


def read(text):
    return " ".join(s.pinyin for s in p.annotate(text) if s.pinyin)


class Readings(unittest.TestCase):
    def test_context_decides_the_reading(self):
        for text, expected in {
            "我去银行": "wǒ qù yín háng",
            "他跑得很快": "tā pǎo de hěn kuài",
            "他得了一等奖": "tā dé le yī děng jiǎng",
            "这只猫": "zhè zhī māo",
            "我只有一个": "wǒ zhǐ yǒu yī gè",
            "他慢慢地走": "tā màn màn de zǒu",
            "孩子长大了": "hái zi zhǎng dà le",
            "头发很长": "tóu fa hěn cháng",
            "我睡不着": "wǒ shuì bù zháo",
            "每年都会来": "měi nián dōu huì lái",
            "他们喜欢音乐": "tā men xǐ huan yīn yuè",
        }.items():
            with self.subTest(text):
                self.assertEqual(read(text), expected)

    def test_whole_phrase_decides_the_reading(self):
        for text, char, expected in (
            ("衣服干了", "干", "gān"),
            ("他干了一天活", "干", "gàn"),
            ("睡个好觉", "觉", "jiào"),
            ("睡前感觉很累", "觉", "jué"),
            ("请重说一次", "重", "chóng"),
            ("这个包很重", "重", "zhòng"),
            ("他中了大奖", "中", "zhòng"),
            ("她在比赛中获奖了", "中", "zhōng"),
            ("请了三天假", "假", "jià"),
            ("你今天有空吗", "空", "kòng"),
            ("你什么时候还？", "还", "huán"),
            ("还", "还", "hái"),
            ("他们处得很好", "处", "chǔ"),
            ("他写了两行字", "行", "háng"),
            ("你来得了吗", "了", "liǎo"),
            ("她赢得了比赛", "了", "le"),
        ):
            with self.subTest(text):
                found = next(s for s in p.annotate(text) if s.char == char)
                self.assertEqual((found.pinyin, found.sure), (expected, True))

    def test_guesses_are_marked(self):
        self.assertFalse(p.annotate("他为人老实")[1].sure)
        self.assertIn('class="unsure"', p.ruby_html("他为人老实"))

    def test_every_character_is_kept(self):
        text = "A1: 你好，<b>world</b>！\n再见"
        self.assertEqual("".join(s.char for s in p.annotate(text)), text)
        self.assertNotIn("<b>", p.ruby_html(text))


class ModelPinyin(unittest.TestCase):
    def test_removed(self):
        for text, expected in {
            "Use 银行 (yín háng) here": "Use 银行 here",
            "银行（yínháng）": "银行",
            "Say nǐ hǎo 你好": "Say 你好",
            "The café is open": "The café is open",
            "的 (de) alone": "的 alone",
            "去银行（yin hang）吧": "去银行吧",
            "一 (one) thing": "一 (one) thing",
            "Use 了 (completed action)": "Use 了 (completed action)",
        }.items():
            with self.subTest(text):
                self.assertEqual(p.strip_model_pinyin(text), expected)


if __name__ == "__main__":
    unittest.main()
