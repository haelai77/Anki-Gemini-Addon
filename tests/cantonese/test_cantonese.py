import unittest

from tests.dictionaries import CANTONESE


class Characters(unittest.TestCase):
    def test_simplified_keeps_the_length_and_the_readings(self):
        text = "我哋一齊食好味嘅中國菜。"
        self.assertEqual(CANTONESE.dictionary.simplified(text), "我哋一齐食好味嘅中国菜。")
        self.assertIn("国<rt>gwok3</rt>", CANTONESE.ruby_html(text, True))
        self.assertIn("國<rt>gwok3</rt>", CANTONESE.ruby_html(text, False))
