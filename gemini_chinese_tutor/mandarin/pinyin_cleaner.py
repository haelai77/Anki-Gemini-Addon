"""Keeps Gemini's own pinyin out: only dictionary pinyin is shown."""

from __future__ import annotations

import re

from .pinyin_spelling import PinyinSpelling
from .word_reader import WordReader

_LATIN_WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*")
_IN_BRACKETS = re.compile(r"([\u3400-\u9fff]+)\s*[(（]([a-zü'’ ]+)[)）]", re.IGNORECASE)
_BRACKETS = re.compile(r"\s*[(（\[]([^()（）\[\]]+)[)）\]]")


class PinyinCleaner:
    """Removes pinyin from a text."""

    def __init__(self, word_reader: WordReader) -> None:
        self._word_reader = word_reader

    def clean(self, text: str) -> str:
        """Remove any pinyin the model wrote despite being told not to."""
        text = _IN_BRACKETS.sub(self._drop_toneless, text)
        text = _BRACKETS.sub(self._drop_toned, text)
        text = _LATIN_WORD.sub(
            lambda match: "\0" if PinyinSpelling.is_toned_pinyin(match[0]) else match[0], text
        )
        text = re.sub(r"\s*[(（\[]\s*\0(?:[\s,;/·-]*\0)*\s*[)）\]]", "", text)
        return re.sub(r"[ \t]*\0", "", text)

    @staticmethod
    def _drop_toned(match: re.Match) -> str:
        """Drop (péng you): it is all pinyin, although one syllable has no tone mark."""
        words = match[1].split()
        all_pinyin = all(map(PinyinSpelling.is_pinyin, words))
        return "" if all_pinyin and any(map(PinyinSpelling.is_toned_pinyin, words)) else match[0]

    def _drop_toneless(self, match: re.Match) -> str:
        """的 (de) becomes 的, but 一 (one) stays: only a real reading of the word is removed."""
        word, in_brackets = match[1], match[2]
        letters = re.sub(r"[^a-zü]", "", in_brackets.lower())
        endings = {""}  # what the last characters could sound like
        for char in reversed(word):
            endings = {
                plain + ending
                for plain in map(
                    PinyinSpelling.without_tones, self._word_reader.character_readings(char)
                )
                for ending in endings
                if letters.endswith(plain + ending)
            }
            if letters in endings:
                return word
        return match[0]
