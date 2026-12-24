"""The Mandarin tools, joined up."""

from __future__ import annotations

import html

from .cedict import Cedict
from .pinyin_annotator import PinyinAnnotator
from .pinyin_cleaner import PinyinCleaner
from .ruby_renderer import RubyRenderer
from .word_lookup import WordLookup
from .word_reader import WordReader


class Mandarin:
    """One of each tool, sharing a dictionary, so that it is loaded only once."""

    def __init__(self) -> None:
        self.cedict = Cedict()
        self.word_reader = WordReader(self.cedict)
        self.annotator = PinyinAnnotator(self.cedict, self.word_reader)
        self.cleaner = PinyinCleaner(self.word_reader)
        self.lookup = WordLookup(self.cedict, self.annotator)

    def load(self) -> None:
        """The dictionaries take a second or two, so do it before they are needed."""
        self.lookup.look_up_word("你好", "你好")

    def ruby_html(self, text: str, choices=(), dropped=None, **marks) -> str:
        """The text with pinyin above it. ``choices`` are the readings Gemini chose."""
        renderer = RubyRenderer(lambda text: self.annotator.annotate(text, choices))
        return renderer.render(text, dropped, **marks)

    def plain_html(self, text) -> str:
        """Model text with its own pinyin removed. Meanings and pinyin are on hover."""
        return html.escape(self.cleaner.clean(str(text or "")))
