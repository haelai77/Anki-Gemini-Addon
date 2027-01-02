"""Offline word lookup for the hover popup over Cantonese text (no AI)."""

from __future__ import annotations

from collections.abc import Iterator

from ..mandarin.cedict import Cedict
from ..mandarin.syllable import HANZI
from .cantonese_dictionary import CantoneseDictionary
from .jyutping_annotator import JyutpingAnnotator


class CantoneseLookup:
    """Finds a Cantonese word's reading and meaning."""

    def __init__(
        self, cedict: Cedict, dictionary: CantoneseDictionary, annotator: JyutpingAnnotator
    ) -> None:
        self._cedict = cedict
        self._dictionary = dictionary
        self._annotator = annotator

    def look_up(self, text: str, index: int, simplified: bool) -> dict | None:
        """Describe the word covering ``text[index]``, as ``WordLookup.look_up`` does.

        ``text`` is in traditional characters. ``simplified`` is how the word is given back.
        """
        if not 0 <= index < len(text) or not HANZI.match(text[index]):
            return None
        start, end = self._word_at(text, index)
        word, here = text[start:end], self._annotator.annotate(text)[start:end]
        reading = " ".join(syllable.pinyin for syllable in here)
        found = sorted(self._dictionary.entries_for(word), key=lambda entry: entry[0] != reading)
        if not found or found[0][0] != reading:  # Mandarin words are only in the other dictionary
            mandarin = self._cedict.entries.get(self._dictionary.simplified(word), [])
            found = [["", meaning] for _, meaning in mandarin[:1]] + found
        simple = self._dictionary.simplified(word)
        return {
            "word": simple if simplified else word,
            "start": start,
            "length": end - start,
            "pinyin": reading,
            "sure": all(syllable.sure for syllable in here),
            **self._cedict.lengths(simple, found[0][1] if found else ""),
            "others": [
                {"pinyin": jyutping, **self._cedict.lengths(simple, meaning)}
                for jyutping, meaning in found[1:]
                if jyutping != reading
            ][:2],
        }

    def _word_at(self, text: str, index: int) -> tuple[int, int]:
        """Where the word covering ``index`` starts and ends."""
        return next((start, end) for start, end in self._pieces(text) if end > index)

    def word_spans(self, text: str) -> list[tuple[int, int]]:
        """(start, end) of each word, like ``PinyinAnnotator.word_spans``."""
        return [(start, end) for start, end in self._pieces(text) if HANZI.match(text[start])]

    def _pieces(self, text: str) -> Iterator[tuple[int, int]]:
        """Splits a text into words and single characters, taking the longest words first."""
        start = 0
        while start < len(text):
            for size in range(min(6, len(text) - start), 0, -1):
                if size == 1 or self._dictionary.is_word(text[start : start + size]):
                    break
            yield start, start + size
            start += size
