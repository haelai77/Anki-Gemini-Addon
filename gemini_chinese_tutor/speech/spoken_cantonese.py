"""Writes a Cantonese text in the sounds of its voice."""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from ..cantonese.cantonese import Cantonese
from ..mandarin.syllable import Syllable
from .cantonese_sounds import CantoneseSounds
from .sound import Sound
from .spoken_text import SpokenText

_TRADITIONAL = str.maketrans("两万点", "兩萬點")  # what a number can be written with
_LONGEST_WORD = 4


class SpokenCantonese(SpokenText):
    """The jyutping that the panel shows. The text has to be in traditional characters."""

    def __init__(self, cantonese: Cantonese) -> None:
        self._cantonese = cantonese

    def _annotate(self, text: str, readings: Iterable[Sequence[str]]) -> list[Syllable]:
        return self._cantonese.annotator.annotate(text)

    def _own_characters(self, spelled: str) -> str:
        return spelled.translate(_TRADITIONAL)

    def _sounds(self, syllables: list[Syllable]) -> list[Sound | None]:
        return [
            CantoneseSounds.of(syllable.pinyin or syllable.char.lower()) for syllable in syllables
        ]

    def _pause(self, sign: str) -> Sound:
        return CantoneseSounds.of(sign)

    def _word_starts(self, syllables: list[Syllable]) -> set[int]:
        """``Syllable.word`` is no help: the word list leaves out words that are read the usual way."""
        text = "".join(syllable.char for syllable in syllables)
        is_word, starts, place = self._cantonese.dictionary.is_word, set(), 0
        while place < len(text):
            starts.add(place)
            sizes = range(min(_LONGEST_WORD, len(text) - place), 1, -1)
            place += next((n for n in sizes if is_word(text[place : place + n])), 1)
        return starts
