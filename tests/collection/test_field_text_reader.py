import unittest

from tests.dictionaries import FIELD_READER

word_in = FIELD_READER.word_in


class WordInAField(unittest.TestCase):
    def test_extra_text_is_dropped(self):
        for field, word in [
            ("你好 (nǐ hǎo)", "你好"),
            ("你好[ni3 hao3]", "你好"),
            ("你好nǐhǎo", "你好"),
            ("nǐ hǎo 你好", "你好"),
            ("学习 學習", "学习"),
            ("学习／學習", "学习"),
            ("学习 to study, to learn", "学习"),
            ("学习 - to study", "学习"),
            ("(量) 个", "个"),
            ("你好！", "你好"),
            ("卡拉OK", "卡拉OK"),
            ("T恤", "T恤"),
            ("除了…以外", "除了...以外"),
            ("<div>打<b>电话</b></div>[sound:打电话.mp3]", "打电话"),
            ("[sound:你好.mp3]", ""),
            ("the character 气", ""),
            ("", ""),
        ]:
            with self.subTest(field):
                self.assertEqual(word_in(field), word)

    def test_a_field_you_chose_is_read_more_freely(self):
        self.assertEqual(word_in("the character 气", strict=False), "气")
        self.assertEqual(word_in("我在学校学习。<br>to study (学习)", strict=False), "我在学校学习")
        self.assertEqual(word_in("我在学校学习。<br>学习", strict=False), "学习")
