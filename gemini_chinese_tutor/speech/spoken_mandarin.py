"""Writes a Mandarin text in the sounds of its voice."""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from ..mandarin.mandarin import Mandarin
from ..mandarin.syllable import Syllable
from .melo_sounds import MeloSounds
from .sound import Sound
from .spoken_text import SpokenText
from .tone_changes import ToneChanges


class SpokenMandarin(SpokenText):
    """The pinyin that the panel shows, with the tones as they are said."""

    def __init__(self, mandarin: Mandarin) -> None:
        self._mandarin = mandarin

    def _annotate(self, text: str, readings: Iterable[Sequence[str]]) -> list[Syllable]:
        return self._mandarin.annotator.annotate(text, readings)

    def _sounds(self, syllables: list[Syllable]) -> list[Sound | None]:
        spoken = ToneChanges.spoken(syllables)
        return [
            MeloSounds.of(said or syllable.char.lower())
            for said, syllable in zip(spoken, syllables)
        ]

    def _pause(self, sign: str) -> Sound:
        return MeloSounds.of(sign)

    def _word_starts(self, syllables: list[Syllable]) -> set[int]:
        """Where words start. 很长 and 跑得快 aren't in the dictionary, so they are several."""
        known, starts, place = self._mandarin.cedict.entries, set(), 0
        while place < len(syllables):
            end = place + max(len(syllables[place].word), 1)
            while place < end:
                starts.add(place)
                chars = "".join(syllable.char for syllable in syllables[place:end])
                sizes = range(len(chars), 0, -1)
                place += next((size for size in sizes if chars[:size] in known), 1)
        return starts
