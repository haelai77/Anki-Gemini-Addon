import unittest

from gemini_chinese_tutor.speech.number_reader import NumberReader


class InCharacters(unittest.TestCase):
    def test_numbers(self):
        for text, expected in (
            ("下午3点", "下午三点"),
            ("2024年", "二零二四年"),
            ("10月12日", "十月十二日"),
            ("2个人", "两个人"),
            ("2月", "二月"),
            ("第2课", "第二课"),
            ("105块", "一百零五块"),
            ("1,200", "一千二百"),
            ("10050", "一万零五十"),
            ("110", "一百一十"),
            ("3.5公里", "三点五公里"),
            ("50%", "百分之五十"),
            ("7:30", "七点三十"),
            ("0", "零"),
            ("没有数字", "没有数字"),
        ):
            with self.subTest(text):
                self.assertEqual(NumberReader.in_characters(text)[0], expected)

    def test_where_each_character_comes_from(self):
        self.assertEqual(NumberReader.in_characters("有12个"), ("有十二个", [0, 1, 1, 3]))
