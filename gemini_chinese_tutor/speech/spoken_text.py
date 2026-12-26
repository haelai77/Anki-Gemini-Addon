"""Writes a text in the sounds of the voice."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field

from ..mandarin.mandarin import Mandarin
from ..mandarin.syllable import Syllable
from .melo_sounds import MeloSounds, Sound
from .number_reader import NumberReader
from .tone_changes import ToneChanges

_COMMAS = "，,、；;：:—…"
_ENDS = {"。": "。", ".": "。", "\n": "。", "！": "！", "!": "！", "？": "？", "?": "？"}


@dataclass
class Word:
    """A word, and where its characters are among those with pinyin above them, for highlighting.
    None stands for a character that isn't there, such as those of 十二 when the text says 12."""

    text: str = ""
    places: list[int | None] = field(default_factory=list)


@dataclass
class Sentence:
    """What to send to the voice at once."""

    sounds: list[Sound] = field(default_factory=list)
    characters: list[int] = field(default_factory=list)  # places in ``sounds``


@dataclass
class Speech:
    """A whole text. ``words`` are those of all the sentences together."""

    words: list[Word] = field(default_factory=list)
    sentences: list[Sentence] = field(default_factory=list)

    def finish(self, sentence: Sentence, end: str) -> None:
        if sentence.sounds:
            sentence.sounds.append(MeloSounds.of(end))
            self.sentences.append(sentence)


class SpokenText:
    """Gives the voice the pinyin that the panel shows, with the tones as they are said."""

    def __init__(self, mandarin: Mandarin) -> None:
        self._mandarin = mandarin

    def of_text(self, text: str, readings: Iterable[Sequence[str]] = ()) -> Speech:
        """Sentence by sentence, so that the first is soon ready."""
        annotate = self._mandarin.annotator.annotate
        shown, characters = [], 0  # how many characters with pinyin come before each place
        for syllable in annotate(text, readings):
            shown.append((characters, bool(syllable.pinyin)))
            characters += bool(syllable.pinyin)
        spelled, places = NumberReader.in_characters(text)
        return self._write(annotate(spelled, readings), [shown[place] for place in places])

    def _write(self, syllables: list[Syllable], shown: list[tuple[int, bool]]) -> Speech:
        speech, sentence, pause = Speech(), Sentence(), False
        spoken, starts = ToneChanges.spoken(syllables), self._word_starts(syllables)
        for i, syllable in enumerate(syllables):
            char, (place, has_pinyin) = syllable.char, shown[i]
            if char in _ENDS:
                speech.finish(sentence, _ENDS[char])
                sentence, pause = Sentence(), False
            elif char in _COMMAS:
                pause = True
            elif sound := MeloSounds.of(spoken[i] or char.lower()):
                if pause and sentence.sounds:
                    sentence.sounds.append(MeloSounds.of("，"))
                pause = False
                if i in starts or not sentence.sounds:
                    speech.words.append(Word())
                speech.words[-1].text += char
                speech.words[-1].places.append(place if has_pinyin else None)
                sentence.characters.append(len(sentence.sounds))
                sentence.sounds.append(sound)
        speech.finish(sentence, "。")
        return speech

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
