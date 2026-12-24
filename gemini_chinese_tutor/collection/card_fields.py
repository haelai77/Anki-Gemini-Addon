"""Which fields of a note type hold the Chinese word and its meaning."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, field, replace

from ..mandarin.syllable import HANZI
from .field_text_reader import FieldTextReader

# Japanese and Korean decks use Chinese characters too.
_KANA_HANGUL = re.compile(r"[\u3041-\u3096\u30a1-\u30fa\uac00-\ud7af]")


@dataclass(frozen=True)
class CardFields:
    """Positions of the fields to read. Later ones are used if the earlier ones are empty."""

    reader: FieldTextReader = field(repr=False, compare=False)
    names: tuple[str, ...] = ()
    word: tuple[int, ...] = ()
    meaning: tuple[int, ...] = ()
    strict: bool = True  # skip Chinese that is part of other text
    chosen: int | None = None  # the field you chose, which is read more freely
    skip_other_languages: bool = True
    other_language: bool = False  # the whole note type looks Japanese or Korean

    @staticmethod
    def has_kana_or_hangul(text: str) -> bool:
        return bool(_KANA_HANGUL.search(text))

    def is_other_language(self, values: Sequence[str]) -> bool:
        """True for a Japanese or Korean card, whose characters are not Chinese words."""
        return self.other_language or (
            self.skip_other_languages
            and self.has_kana_or_hangul(" ".join(map(self.reader.plain_text, values)))
        )

    def read(self, values: Sequence[str]) -> tuple[str, str]:
        """A note's Chinese word, empty if it has none, and its meaning.

        ``values`` are the raw texts of the note's fields.
        """
        if self.is_other_language(values):
            return "", ""
        for place in self.word:
            strict = self.strict and place != self.chosen
            if word := self.reader.word_in(values[place], strict):
                return word, self._read_meaning(values, place, word)[1]
        return "", ""

    def _read_meaning(self, values: Sequence[str], word_place: int, word: str) -> tuple[int, str]:
        """Which field the meaning comes from (-1 for none) and its text."""
        for place in sorted(self.meaning, key=lambda place: place == word_place):
            if place == word_place:
                text = self.reader.translation_in(values[place], word)
            else:
                text = self.reader.plain_text(values[place])
            if text:
                return place, text[:200]
        return -1, ""

    def with_choice(
        self, word: str | None, meaning: str | None, any_language: bool = False
    ) -> CardFields:
        """Apply what you chose in the panel.

        ``word`` and ``meaning`` are field names, or None for automatic; no meaning is "".
        ``any_language`` also uses cards that look Japanese or Korean.
        """
        fields = self
        if any_language:
            fields = replace(fields, skip_other_languages=False, other_language=False)
        if word in fields.names:
            first = fields.names.index(word)
            # The others stay as a fallback, for cards that have the word somewhere else.
            others = tuple(place for place in fields.word if place != first)
            fields = replace(fields, word=(first, *others), chosen=first)
        if meaning == "":
            fields = replace(fields, meaning=())
        elif meaning in fields.names:
            fields = replace(fields, meaning=(fields.names.index(meaning),))
        return fields

    def options(self, values: Sequence[str]) -> tuple[list, list]:
        """What you can choose from on this card, as words and as meanings.

        Each is [field name, text, in use?].
        """
        word, _ = self.read(values)
        words = self._words_on_card(values, word)
        used = self._read_meaning(values, words[word], word)[0] if word else -1
        meanings = self._meanings_on_card(values, word, used)

        def by_place(option: tuple[str, int]) -> int:
            return option[1]

        return (
            [
                [self.names[place], text, text == word]
                for text, place in sorted(words.items(), key=by_place)
            ],
            [
                [self.names[place], text, place == used]
                for text, place in sorted(meanings.items(), key=by_place)
            ],
        )

    def _words_on_card(self, values: Sequence[str], word: str) -> dict[str, int]:
        """Each different word and the first field that has it."""
        words: dict[str, int] = {}
        for place in dict.fromkeys([*self.word, *range(len(values))]):
            # The word in use is shown as it is, even if a free choice would read more.
            if word and self.reader.word_in(values[place]) == word:
                there = word
            else:
                there = self.reader.word_in(values[place], strict=False)
            if there:
                words.setdefault(there, place)
        return words

    def _meanings_on_card(self, values: Sequence[str], word: str, used: int) -> dict[str, int]:
        """Each different meaning and its field: the one in use, if the text is there twice."""
        meanings: dict[str, int] = {}
        for place in sorted(range(len(values)), key=lambda place: place != used):
            text = self.reader.translation_in(values[place], word)
            if text and not HANZI.search(values[place]):
                text = self.reader.plain_text(values[place])
            if text and not re.match(r"https?:|/\w", text):
                meanings.setdefault(text, place)
        return meanings
