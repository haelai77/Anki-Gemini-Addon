import unittest

from gemini_chinese_tutor.mandarin.ruby_renderer import RubyRenderer
from tests.dictionaries import MANDARIN

annotate = MANDARIN.annotator.annotate
ruby_html = RubyRenderer(annotate).render


class Html(unittest.TestCase):
    def test_guesses_are_marked(self):
        self.assertFalse(annotate("他为人老实")[1].sure)
        self.assertIn('class="unsure"', ruby_html("他为人老实"))

    def test_every_character_is_kept(self):
        text = "A1: 你好，<b>world</b>！\n再见"
        self.assertEqual("".join(s.char for s in annotate(text)), text)
        self.assertNotIn("<b>", ruby_html(text))

    def test_dropped_words_are_shown_without_changing_the_pinyin(self):
        self.assertEqual(
            ruby_html("我很好。", dropped={1: "是"}).replace("<del>是</del>", ""),
            ruby_html("我很好。"),
        )
        self.assertTrue(ruby_html("我去", dropped={2: "了"}).endswith("<del>了</del>"))
        self.assertTrue(
            ruby_html("我去", dropped={2: "ice cream, tea了吧"}).endswith(
                "<del>ice cream</del><del>tea</del><del>了</del><del>吧</del>"
            )
        )
