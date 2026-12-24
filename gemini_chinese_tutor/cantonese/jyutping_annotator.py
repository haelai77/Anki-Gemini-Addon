"""Dictionary-based jyutping for Cantonese. No AI is involved anywhere in this folder.

ToJyutping's word list gives most readings. It is less good at everyday characters that stand
alone, so those have small rules (``JyutpingRules``). Readings that are still a guess are returned
with ``sure=False``.
"""

from __future__ import annotations

from dataclasses import replace
from functools import cached_property

from ..mandarin.syllable import HANZI, Syllable
from ..vendored_packages import VendoredPackages
from .cantonese_dictionary import CantoneseDictionary
from .jyutping_rules import JyutpingRules


class JyutpingAnnotator:
    """Turns a text in traditional characters into syllables."""

    def __init__(self, dictionary: CantoneseDictionary) -> None:
        self._dictionary = dictionary

    @cached_property
    def _word_list(self):
        """The word list as nested dictionaries, one character deep each."""
        with VendoredPackages():
            from ToJyutping.Trie import root
        return root

    def load(self) -> None:
        self._word_list  # looking at it once loads the word list

    def annotate(self, text: str, simplified: bool = False) -> list[Syllable]:
        """Each character with its jyutping, like ``PinyinAnnotator.annotate``.

        ``simplified`` gives simplified characters back. ``text`` is traditional either way,
        because the word list is.
        """
        syllables = self._annotate(text)
        if not simplified:
            return syllables
        return [
            replace(syllable, char=self._dictionary.simplified(syllable.char))
            for syllable in syllables
        ]

    def _annotate(self, text: str) -> list[Syllable]:
        syllables: list[Syllable] = []
        place = 0
        while place < len(text):
            if not HANZI.match(text[place]):
                syllables.append(Syllable(text[place]))
                place += 1
                continue
            size, readings = self._longest_word(text, place)
            sure = bool(readings)
            if size == 1:
                char = text[place]
                before = text[place - 1] if place and HANZI.match(text[place - 1]) else ""
                after = text[place + 1 : place + 2]
                after = after if HANZI.match(after) else ""
                alone = not self._is_in_word(text, place)
                if ruled := JyutpingRules.for_character(char, before, after, alone):
                    readings, sure = [ruled], True
                sure = sure and not (alone and char in JyutpingRules.GUESSES)
            word = text[place : place + size]
            for char, reading in zip(word, readings or [""]):
                syllables.append(Syllable(char, reading or "?", sure, word))
            place += size
        return syllables

    def _longest_word(self, text: str, start: int) -> tuple[int, list[str]]:
        """The longest word at ``start``: its length and readings. No readings if it is unknown."""
        size, readings = 1, []
        for length in range(min(8, len(text) - start), 1, -1):
            if own := JyutpingRules.WORDS.get(text[start : start + length]):
                size, readings = length, own.split()
                break
        node = self._word_list
        for end in range(start + 1, len(text) + 1):
            node = node.get(text[end - 1])
            if node is None:
                break
            if text[start:end] in JyutpingRules.SKIP:
                continue
            if node.v and (end - start > size or not readings):
                size = end - start
                first = node.v[0]
                readings = [first.jyutping] if size == 1 else [one.jyutping for one in first]
        return size, readings

    def _is_in_word(self, text: str, place: int) -> bool:
        """Whether the character is part of a longer dictionary word.

        The word list leaves out words that are read the usual way, such as 相信.
        """
        for size in (4, 3, 2):
            for start in range(max(0, place - size + 1), min(place, len(text) - size) + 1):
                if self._dictionary.is_word(text[start : start + size]):
                    return True
        return False
