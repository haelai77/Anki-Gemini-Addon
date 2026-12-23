import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from gemini_chinese_tutor import pinyin_tools as p
from gemini_chinese_tutor.dictionary import look_up_word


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

    def test_neighbours_can_call_for_the_other_reading(self):
        for text, expected in {
            "他研究地方戏曲": "tā yán jiū dì fāng xì qǔ",
            "这个地方很好": "zhè ge dì fang hěn hǎo",
            "他把手伸进袖子": "tā bǎ shǒu shēn jìn xiù zi",
            "门的把手坏了": "mén de bǎ shou huài le",
            "果树开始结果了": "guǒ shù kāi shǐ jiē guǒ le",
            "结果他没来": "jié guǒ tā méi lái",
            "没有结果。": "méi yǒu jié guǒ",
            "他高兴得了不得": "tā gāo xìng de liǎo bù de",
        }.items():
            with self.subTest(text):
                self.assertEqual(read(text), expected)

    def test_words_with_several_readings_are_guesses(self):
        for word in ("同行", "地道", "朝阳"):
            with self.subTest(word):
                self.assertFalse(all(s.sure for s in p.annotate(word)))
        self.assertTrue(p.annotate("地道")[0].sure)  # only the character in doubt
        self.assertTrue(all(s.sure for s in p.annotate("尽快")))  # "see 尽快" is no second one

    def test_chosen_readings_fit_the_word(self):
        for word, reading in {**p.OVERRIDES, **p.EVERYDAY}.items():
            self.assertEqual(len(word), len(reading.split()), word)

    def test_light_tones_survive_in_longer_words(self):
        for text, expected in {
            "孙子": "sūn zi",
            "狮子": "shī zi",
            "金子": "jīn zi",
            "好消息": "hǎo xiāo xi",
            "老师有黑头发。": "lǎo shī yǒu hēi tóu fa",
            "要多穿衣服。": "yào duō chuān yī fu",
            "到时候": "dào shí hou",
            "老师傅": "lǎo shī fu",
            "延误": "yán wù",
            "听得见": "tīng de jiàn",
            # and the ones that must keep their full tone
            "成长期": "chéng zhǎng qī",
            "个别人": "gè bié rén",
            "好人家": "hǎo rén jiā",
            "见笑大方": "jiàn xiào dà fāng",
            "打手势": "dǎ shǒu shì",
            "明朝": "míng cháo",
            "西门子": "xī mén zǐ",
        }.items():
            with self.subTest(text):
                self.assertEqual(read(text), expected)

    def test_tying_and_departments(self):
        for text, char, expected in (
            ("他在正式场合会系上领带。", "系", "jì"),
            ("请系好安全带。", "系", "jì"),
            ("他把鞋带系好了。", "系", "jì"),
            ("中文系上课了。", "系", "xì"),
            ("他穿着一件外套。", "着", "zhe"),
            ("他的穿着很讲究。", "着", "zhuó"),
            ("消防队长在现场。", "长", "zhǎng"),
            ("他做得来。", "得", "de"),
        ):
            with self.subTest(text):
                self.assertEqual(next(s.pinyin for s in p.annotate(text) if s.char == char), expected)

    def test_agrees_with_the_dictionary(self):
        """Every CC-CEDICT word with a single reading: what we call certain must be that reading."""
        by_hand = {**p.OVERRIDES, **p.EVERYDAY, **p.SAGES}
        wrong, checked = [], 0
        for word in p.entries():
            only = p._only_reading(word) if len(word) > 1 and word not in by_hand else None
            if not only or len(only) != len(word):
                continue
            checked += 1
            wrong += [
                (word, char, shown, listed)
                for char, (shown, sure), listed in zip(word, p._word(word, "", ""), only)
                if sure and shown != listed and char not in "一不儿"
            ]
        self.assertGreater(checked, 80_000)
        self.assertEqual(wrong[:20], [])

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
