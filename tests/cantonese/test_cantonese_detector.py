import unittest

from gemini_chinese_tutor.cantonese.cantonese_detector import CantoneseDetector

CANTONESE = """今日我想請你嚟我屋企食晚飯。請六點嚟。我哋一齊食好味嘅中國菜。
今日我想请你嚟我屋企食晚饭
我系学生
我昨日買咗本書
佢唔喺度
你食咗飯未呀
听日几点返工
我鍾意飲茶
今日嘅课有啲难。我唔系好明。
我去咗的士站
呢架車好貴，我唔買
佢冇嚟，因為佢病咗"""

MANDARIN = """今天我想邀请你吃晚饭在我家。请问来到六点钟。我们一起吃好吃的的菜。
今日天气很好
我们的关系很好
我們的關係很好
他是中文系的学生
桌子上有一个杯子
我买书
两个人的联系
你好
老师说这个系很大
他目前不在家，去的士站了
我朋友叫阿梅，她喜欢食堂
这家店好多人
您几位
我昨天买了衣服，现在后悔了
今日我很高兴"""


class CantoneseDetectorTest(unittest.TestCase):
    def test_cantonese_in_either_kind_of_characters(self):
        for text in CANTONESE.splitlines():
            with self.subTest(text):
                self.assertTrue(CantoneseDetector.is_cantonese(text))

    def test_mandarin_even_with_words_that_look_cantonese(self):
        for text in MANDARIN.splitlines():
            with self.subTest(text):
                self.assertFalse(CantoneseDetector.is_cantonese(text))

    def test_a_cantonese_word_in_a_mandarin_sentence(self):
        self.assertFalse(CantoneseDetector.is_cantonese("我不知道佢是谁"))
