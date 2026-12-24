import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parents[1]))

from gemini_chinese_tutor import cantonese
from gemini_chinese_tutor.cantonese import annotate, clean, look_up, simplified
from gemini_chinese_tutor.gemini import Gemini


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


class Characters(unittest.TestCase):
    def test_simplified_slips_are_put_right(self):
        self.assertEqual(clean("系呀，我喺铺头买咗本书。"), "係呀，我喺鋪頭買咗本書。")
        self.assertEqual(clean("之后我发觉好后悔"), "之後我發覺好後悔")

    def test_good_text_is_left_alone(self):
        for text in ("唔該晒你。", "你等我睇吓先。", "皇后喺公里外。", "佢着咗件紅色衫。"):
            self.assertEqual(clean(text), text)

    def test_its_own_jyutping_is_removed(self):
        self.assertEqual(clean("佢 (keoi5) 食飯 sik6 faan6。"), "佢 食飯。")
        self.assertEqual(clean("我買咗部 iphone6 同 mp3"), "我買咗部 iphone6 同 mp3")

    def test_simplified_keeps_the_length_and_the_readings(self):
        text = "我哋一齊食好味嘅中國菜。"
        self.assertEqual(simplified(text), "我哋一齐食好味嘅中国菜。")
        self.assertIn("国<rt>gwok3</rt>", cantonese.html(text, True))
        self.assertIn("國<rt>gwok3</rt>", cantonese.html(text, False))


class LookUp(unittest.TestCase):
    def test_cantonese_word(self):
        found = look_up("佢哋喺屋企。", 0, False)
        self.assertEqual((found["word"], found["pinyin"]), ("佢哋", "keoi5 dei6"))
        self.assertIn("they", found["meaning"])

    def test_word_shared_with_mandarin(self):
        found = look_up("我鍾意飲茶同食蘋果", 7, True)
        self.assertEqual((found["word"], found["pinyin"]), ("苹果", "ping4 gwo2"))
        self.assertIn("apple", found["meaning"])

    def test_nothing_there(self):
        self.assertIsNone(look_up("好。", 1, False))
        self.assertIsNone(look_up("好", 5, False))


class Asking(unittest.TestCase):
    def ask(self, **options):
        sent = {}

        def call(model, prompt, schema):
            sent.update(prompt=prompt, schema=schema)
            return {"english": "Hi.", "chinese": "你好。", "cantonese": "你好呀。"}

        gemini = Gemini("key", ["model"])
        with mock.patch.object(gemini, "_call", side_effect=call):
            found = gemini.passage("好", "", [], "known", 1, **options)
        return found, sent

    def test_only_when_wanted(self):
        _, sent = self.ask()
        self.assertNotIn("cantonese", sent["schema"]["properties"])
        self.assertNotIn("Cantonese", sent["prompt"])

    def test_comes_with_the_text(self):
        found, sent = self.ask(cantonese=True)
        self.assertEqual(found["cantonese"], "你好呀。")
        self.assertIn("cantonese", sent["schema"]["required"])


if __name__ == "__main__":
    unittest.main()
