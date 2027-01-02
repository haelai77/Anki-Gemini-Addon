import unittest

from tests.dictionaries import MANDARIN

annotate = MANDARIN.annotator.annotate


def read(text):
    return " ".join(s.pinyin for s in annotate(text) if s.pinyin)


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
            "他长得很高": "tā zhǎng de hěn gāo",
            "我的头发比你的长得多": "wǒ de tóu fa bǐ nǐ de cháng de duō",
            "我睡不着": "wǒ shuì bù zháo",
            "每年都会来": "měi nián dōu huì lái",
            "他们喜欢音乐": "tā men xǐ huan yīn yuè",
        }.items():
            with self.subTest(text):
                self.assertEqual(read(text), expected)

    def test_left_behind_or_fell(self):
        for text, expected in {
            "我昨天把伞落在那里了。": "là",
            "我的手机落在出租车上了。": "là",
            "我把作业落家里了。": "là",
            "书落在地上了。": "luò",
            "叶子落在地上。": "luò",
            "他把目光落在我身上。": "luò",
        }.items():
            with self.subTest(text):
                self.assertEqual(annotate(text)[text.index("落")].pinyin, expected)

    def test_going_round_and_numbered_rows(self):
        for text, char, expected in (
            ("月亮绕着地球转", "转", "zhuàn"),
            ("前面路口往右转", "转", "zhuǎn"),
            ("第二行写错了", "行", "háng"),
            ("第二天行不行", "行", "xíng"),
        ):
            with self.subTest(text):
                self.assertEqual(annotate(text)[text.index(char)].pinyin, expected)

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
                found = next(s for s in annotate(text) if s.char == char)
                self.assertEqual((found.pinyin, found.sure), (expected, True))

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
                self.assertFalse(all(s.sure for s in annotate(word)))
        self.assertTrue(annotate("地道")[0].sure)  # only the character in doubt
        self.assertTrue(all(s.sure for s in annotate("尽快")))  # "see 尽快" is no second one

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
                self.assertEqual(next(s.pinyin for s in annotate(text) if s.char == char), expected)

    def test_rules_do_not_claim_too_much(self):
        for text, char, expected in (
            ("周围的人都转过头来看他", "转", "zhuǎn"),
            ("绕了一圈又转回来了", "转", "zhuǎn"),
            ("他把手机落在了地上", "落", "luò"),
            ("他把东西落在我手里", "落", "luò"),
            ("第一行不行？", "行", "xíng"),
            ("他待人很好", "待", "dài"),
            ("他还在家", "还", "hái"),
        ):
            with self.subTest(text):
                self.assertEqual(annotate(text)[text.index(char)].pinyin, expected)

    def test_staying_giving_back_and_hair(self):
        for text, char, expected in (
            ("我在家待了一天", "待", "dāi"),
            ("我把书还他了", "还", "huán"),
            ("他理了个发", "发", "fà"),
            ("他削苹果", "削", "xiāo"),
        ):
            with self.subTest(text):
                self.assertEqual(annotate(text)[text.index(char)].pinyin, expected)

    def test_staying_somewhere_is_not_waiting_or_treating(self):
        for expected, texts in (
            ("dāi", "在那里待了很久 待了好久 待了很长时间 待了整整一周 待太久了 待久了 待得很无聊 待了那么久 "
                    "我们待到晚上 可以在这里待吗 整个周末都待家里 不想待下去了 多待几天 一个人待着"),
            ("dài", "他待客人很好 他待家人很好 待到山花烂漫时 待他回来 问题待解决 等待了很久 期待着消息 招待得很周到"),
        ):
            for text in texts.split():
                with self.subTest(text):
                    self.assertEqual(annotate(text)[text.index("待")].pinyin, expected)


class Choices(unittest.TestCase):
    """Gemini may say which of the dictionary's readings its own text means."""

    def test_a_choice_settles_only_a_guess(self):
        def got(text, char, *choices):
            s = annotate(text, choices)[text.index(char)]
            return s.pinyin, s.sure

        self.assertEqual(got("这个数很大", "数"), ("shǔ", False))
        self.assertEqual(got("我数一数", "数", ["数一数", "数", "shǔ"]), ("shǔ", True))  # they agree
        self.assertEqual(got("这个数很大", "数", ["这个数", "数", "shù"]), ("shù", False))
        self.assertEqual(got("毛巾是干的", "干", ["是干的", "干", "gān"]), ("gān", False))
        # Not a reading of the character, not in the text, or already sure.
        self.assertEqual(got("这个数很大", "数", ["这个数", "数", "sù"]), ("shǔ", False))
        self.assertEqual(got("这个数很大", "数", ["那个数", "数", "shù"]), ("shǔ", False))
        self.assertEqual(got("我去银行", "行", ["银行", "行", "xíng"]), ("háng", True))
        # 背在背上: two different readings in one phrase don't say which is which.
        both = (["背在背上", "背", "bēi"], ["背在背上", "背", "bèi"])
        self.assertEqual(got("他把包背在背上", "背", *both), got("他把包背在背上", "背"))

    def test_gemini_may_question_a_usual_reading_but_it_stays_orange(self):
        for text, char, pinyin in (
            ("妈妈得去上班", "得", "děi"),
            ("鱼刺卡在喉咙里", "卡", "qiǎ"),
            ("别把东西落下", "落", "là"),
        ):
            with self.subTest(text):
                s = annotate(text, [[text, char, pinyin]])[text.index(char)]
                self.assertEqual((s.pinyin, s.sure), (pinyin, False))

    def test_a_choice_that_could_mean_two_places_is_ignored(self):
        text = "他把孩子背在背上"
        self.assertEqual(annotate(text, [["背在背上", "背", "bèi"]]), annotate(text))
        text = "我倒了一杯水，杯子倒了"
        self.assertEqual(annotate(text, [["倒了", "倒", "dǎo"]]), annotate(text))
