"""Writes a text in the sounds of a voice."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field

from ..mandarin.syllable import Syllable
from .number_reader import NumberReader
from .sound import Sound

_COMMAS = "，,、；;：:—…"
_ENDS = {"。": "。", ".": "。", "\n": "。", "！": "！", "!": "！", "？": "？", "?": "？"}


@dataclass
class Word:
    """A word, and where its characters are among those with a reading above them, for highlighting.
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

    def finish(self, sentence: Sentence, end: Sound) -> None:
        if sentence.sounds:
            sentence.sounds.append(end)
            self.sentences.append(sentence)


class SpokenText(ABC):
    """Gives a voice the readings that the panel shows. There is one of these for each language."""

    def of_text(self, text: str, readings: Iterable[Sequence[str]] = ()) -> Speech:
        """Sentence by sentence, so that the first is soon ready."""
        shown, characters = [], 0  # how many characters with a reading come before each place
        for syllable in self._annotate(text, readings):
            shown.append((characters, bool(syllable.pinyin)))
            characters += bool(syllable.pinyin)
        spelled, places = NumberReader.in_characters(text)
        syllables = self._annotate(self._own_characters(spelled), readings)
        return self._write(syllables, [shown[place] for place in places])

    @abstractmethod
    def _annotate(self, text: str, readings: Iterable[Sequence[str]]) -> list[Syllable]:
        """Each character with its reading."""

    @abstractmethod
    def _sounds(self, syllables: list[Syllable]) -> list[Sound | None]:
        """What to say for each, or None for a sign that isn't said."""

    @abstractmethod
    def _pause(self, sign: str) -> Sound: ...

    @abstractmethod
    def _word_starts(self, syllables: list[Syllable]) -> set[int]:
        """Where words start. The bar jumps from one to the next, and a word lights up as a whole."""

    def _own_characters(self, spelled: str) -> str:
        """``NumberReader`` writes simplified characters."""
        return spelled

    def _write(self, syllables: list[Syllable], shown: list[tuple[int, bool]]) -> Speech:
        speech, sentence, pause = Speech(), Sentence(), False
        sounds, starts = self._sounds(syllables), self._word_starts(syllables)
        for i, syllable in enumerate(syllables):
            char, (place, has_reading) = syllable.char, shown[i]
            if char in _ENDS:
                speech.finish(sentence, self._pause(_ENDS[char]))
                sentence, pause = Sentence(), False
            elif char in _COMMAS:
                pause = True
            elif sound := sounds[i]:
                if pause and sentence.sounds:
                    sentence.sounds.append(self._pause("，"))
                pause = False
                if i in starts or not sentence.sounds:
                    speech.words.append(Word())
                speech.words[-1].text += char
                speech.words[-1].places.append(place if has_reading else None)
                sentence.characters.append(len(sentence.sounds))
                sentence.sounds.append(sound)
        speech.finish(sentence, self._pause("。"))
        return speech
