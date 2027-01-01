"""Which fields of a note type hold the Chinese word and its meaning."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, field, replace

from .field_text_reader import FieldTextReader

ENTIRE_CARD = ""  # in place of a field's name: you chose to send every field to Gemini
_LONGEST_CARD = 1500  # characters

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
    entire_card: bool = False  # give Gemini every field instead of only the meaning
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

        With ``entire_card``, the meaning is the text of all fields between <card> tags.
        ``values`` are the raw texts of the note's fields.
        """
        if self.is_other_language(values):
            return "", ""
        places = [(place, self.strict and place != self.chosen) for place in self.word]
        if self.entire_card:  # any Chinese will do, if none of the usual fields has a word
            places += [(place, False) for place in range(len(values))]
        for place, strict in places:
            if word := self.reader.word_in(values[place], strict):
                if self.entire_card:
                    return word, self._card_text(values)
                return word, self._read_meaning(values, place, word)
        return "", ""

    def _card_text(self, values: Sequence[str]) -> str:
        """Every field with its name, without pictures, sounds and formatting."""
        texts = ((name, self.reader.plain_text(value)) for name, value in zip(self.names, values))
        lines = (f"{name}: {text}" for name, text in texts if text)
        text = re.sub(r"</?card>", "", "\n".join(lines))
        return f"<card>\n{text[:_LONGEST_CARD]}\n</card>"

    def _read_meaning(self, values: Sequence[str], word_place: int, word: str) -> str:
        for place in sorted(self.meaning, key=lambda place: place == word_place):
            if place == word_place:
                text = self.reader.translation_in(values[place], word)
            else:
                text = self.reader.plain_text(values[place])
            if text:
                return text[:200]
        return ""

    def with_choice(
        self, word: str | None, meaning: str | None, any_language: bool = False
    ) -> CardFields:
        """Apply what you chose in the panel.

        ``word`` is a field name, ENTIRE_CARD, or None for automatic. ``meaning`` could be chosen
        up to version 1.6: a field name, None for automatic, or "" for none.
        ``any_language`` also uses cards that look Japanese or Korean.
        """
        fields = self
        if any_language:
            fields = replace(fields, skip_other_languages=False, other_language=False)
        if word == ENTIRE_CARD:
            fields = replace(fields, entire_card=True)
        elif word in fields.names:
            first = fields.names.index(word)
            # The others stay as a fallback, for cards that have the word somewhere else.
            others = tuple(place for place in fields.word if place != first)
            fields = replace(fields, word=(first, *others), chosen=first)
        if meaning == "":
            fields = replace(fields, meaning=())
        elif meaning in fields.names:
            fields = replace(fields, meaning=(fields.names.index(meaning),))
        return fields

    def words(self, values: Sequence[str]) -> list:
        """The Chinese you can choose from on this card, as [field name, text, in use?]."""
        word, _ = self.read(values)
        words = self._words_on_card(values, word)
        return [
            [self.names[place], text, text == word]
            for text, place in sorted(words.items(), key=lambda option: option[1])
        ]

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
