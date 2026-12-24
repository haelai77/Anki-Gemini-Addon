import unittest

from tests.dictionaries import CANTONESE

clean = CANTONESE.cleaner.clean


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
