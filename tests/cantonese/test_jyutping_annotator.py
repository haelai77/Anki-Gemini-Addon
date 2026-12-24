import unittest

from tests.dictionaries import CANTONESE

annotate = CANTONESE.annotator.annotate


def read(text: str) -> str:
    return " ".join(s.pinyin for s in annotate(text) if s.pinyin)


class Readings(unittest.TestCase):
    def check(self, cases: dict[str, str]) -> None:
        for text, reading in cases.items():
            with self.subTest(text):
                self.assertEqual(read(text), reading)

    def test_whole_sentences(self):
        self.check({
            "今日我想請你嚟我屋企食晚飯。": "gam1 jat6 ngo5 soeng2 ceng2 nei5 lai4 ngo5 uk1 kei2 sik6 maan5 faan6",
            "請六點嚟。": "cing2 luk6 dim2 lai4",
            "佢跑得快過我，但係我高過佢。": "keoi5 paau2 dak1 faai3 gwo3 ngo5 daan6 hai6 ngo5 gou1 gwo3 keoi5",
            "我個女喺房睇緊電視。": "ngo5 go3 neoi2 hai2 fong2 tai2 gan2 din6 si6",
        })

    def test_the_same_character_read_differently(self):
        self.check({
            "呢張枱好重": "ni1 zoeng1 toi2 hou2 cung5",
            "我重想要": "ngo5 zung6 soeng2 jiu3",
            "佢長大咗": "keoi5 zoeng2 daai6 zo2",
            "條褲太長": "tiu4 fu3 taai3 coeng4",
            "佢係組長": "keoi5 hai6 zou2 zoeng2",
            "睇到": "tai2 dou2",
            "去到": "heoi3 dou3",
            "佢呢？": "keoi5 ne1",
            "呢本書": "ni1 bun2 syu1",
            "呢間房好細": "ni1 gaan1 fong2 hou2 sai3",
            "真係咁麻煩": "zan1 hai6 gam3 maa4 faan4",
            "就係咁。": "zau6 hai6 gam2",
            "幫唔到你": "bong1 m4 dou2 nei5",
        })

    def test_rules_leave_real_words_alone(self):
        self.check({"相信": "soeng1 seon3", "正常": "zing3 soeng4", "最近": "zeoi3 gan6", "快樂": "faai3 lok6"})

    def test_guesses_are_marked(self):
        self.assertFalse(next(s for s in annotate("我要背呢啲字") if s.char == "背").sure)
        self.assertTrue(all(s.sure for s in annotate("我好鍾意飲茶")))

    def test_one_syllable_for_each_character(self):
        text = "我買咗 iPhone 6，好貴呀！"
        self.assertEqual("".join(s.char for s in annotate(text)), text)
