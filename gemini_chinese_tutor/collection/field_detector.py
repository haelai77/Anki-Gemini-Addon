"""Finds which field of a card holds the Chinese word, and which one its meaning.

People name their fields in many ways, so this goes by what is in them first and by their
names second. A choice made in the panel always wins.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from statistics import median

from ..mandarin.cedict import Cedict
from .card_fields import CardFields
from .field_text_reader import FieldTextReader

SAMPLE = 300  # notes looked at for each note type

# Names only settle close calls, such as Simplified and Traditional, or Word and Synonyms.
_WORD_YES = re.compile(r"hanzi|simplified|chinese|mandarin|word|vocab|character|汉字|简体|中文|生词|单词", re.I)
_WORD_NO = re.compile(
    r"trad|繁|sentence|example|例|pinyin|拼音|zhuyin|measure|classifier|量词|radical|部首|component"
    r"|synonym|antonym|similar|related|近义|反义|hint|colou?r|tone|usage|note",
    re.I,
)
_MEANING_YES = re.compile(r"meaning|english|definition|translation|gloss|意思|英文|释义", re.I)
_MEANING_NO = re.compile(
    r"sentence|example|例|pinyin|拼音|hint|note|type|speech|\bpos\b|story|url|link|audio|sound"
    r"|image|mnemonic|level|source|usage|\bid\b",
    re.I,
)
_OTHER_LANGUAGE = re.compile(r"kanji|hanja|japanese|日本語|\bkana\b|furigana|romaji", re.I)


class FieldDetector:
    """Guesses the fields of a note type from a sample of its notes."""

    def __init__(self, cedict: Cedict, reader: FieldTextReader) -> None:
        self._cedict = cedict
        self._reader = reader

    def detect(self, collection, note_type: dict) -> CardFields:
        """The fields of one of Anki's note types."""
        # Only notes with Chinese in them: "Basic" may hold many other subjects. The odd ordering
        # spreads the sample over all your decks, and is the same every time.
        rows = collection.db.list(
            "select flds from notes where mid = ? and flds glob ? "
            "order by (id % 100003) * 7919 % 100003 limit ?",
            note_type["id"],
            "*[\u3400-\u9fff]*",
            SAMPLE,
        )
        names = [field["name"] for field in note_type["flds"]]
        return self.guess(names, [row.split("\x1f") for row in rows], note_type["name"])

    def guess(
        self, names: Sequence[str], notes: Sequence[Sequence[str]], type_name: str = ""
    ) -> CardFields:
        """Choose the fields by looking at ``notes``, each a list of raw field texts."""
        names = tuple(names)
        cleaned = [[self._reader.plain_text(value) for value in note] for note in notes]
        with_pinyin = sum(any(map(self._reader.has_pinyin_tones, note)) for note in cleaned)
        # Pinyin shows the deck is for learning Chinese.
        for_chinese = with_pinyin * 3 >= len(notes) > 0
        if not for_chinese:
            if any(map(_OTHER_LANGUAGE.search, (type_name, *names))):
                return CardFields(self._reader, names, other_language=True)
            keep = [
                i
                for i, note in enumerate(cleaned)
                if not CardFields.has_kana_or_hangul(" ".join(note))
            ]
            notes, cleaned = [notes[i] for i in keep], [cleaned[i] for i in keep]
        if not notes:
            return CardFields(self._reader, names)

        words, strict = self._score_words(names, notes)
        word_readings = [
            {
                self._reader.pinyin_letters(word)
                for place in words
                if (word := self._reader.word_in(note[place], strict))
            }
            for note in notes
        ]
        meanings = self._score_meanings(names, cleaned, word_readings)
        return CardFields(
            self._reader,
            names,
            _best_first(words),
            _best_first(meanings),
            strict,
            skip_other_languages=not for_chinese,
        )

    def _score_words(
        self, names: Sequence[str], notes: Sequence[Sequence[str]]
    ) -> tuple[dict[int, float], bool]:
        """Scores for the word, and whether the fields must be read strictly."""
        words = self._score_words_read(names, notes, strict=True)
        # Then cards such as "What does 学习 mean?", if nearly all of them hold a real word.
        read = sum(any(self._reader.word_in(note[place]) for place in words) for note in notes)
        if len(notes) >= 5 and read * 2 < len(notes):
            if freely := self._score_words_read(names, notes, strict=False):
                return freely, False
        return words, True

    def _score_words_read(
        self, names: Sequence[str], notes: Sequence[Sequence[str]], strict: bool
    ) -> dict[int, float]:
        """How likely each field is to hold the word, leaving out those that can't."""
        scores = {}
        for place, name in enumerate(names):
            found = [word for note in notes if (word := self._reader.word_in(note[place], strict))]
            real = sum(word in self._cedict.entries for word in found)
            enough = real * 3 >= len(found) and len(found) * 5 >= len(notes)
            if not strict:
                enough = real * 5 >= len(notes) * 4
            # Few different ones means a measure word or a word type, not the word itself.
            if enough and not _repeats(found):
                scores[place] = (len(found) + real) / len(notes) + _score_name(
                    name, _WORD_YES, _WORD_NO
                )
        return scores

    def _score_meanings(
        self, names: Sequence[str], cleaned: list[list[str]], word_readings: list[set[str]]
    ) -> dict[int, float]:
        """How likely each field is to hold the meaning, leaving out those that can't."""
        scores = {}
        for place, name in enumerate(names):
            there = [
                (note[place], readings)
                for note, readings in zip(cleaned, word_readings)
                if re.search(r"[^\W\d_\u3400-\u9fff]{2,}", note[place])
            ]
            texts = [text for text, _ in there]
            links = sum(bool(re.match(r"https?:|/\w", text)) for text in texts)
            pinyin = sum(self._is_pinyin_of(text, readings) for text, readings in there)
            if (
                len(texts) * 5 < len(cleaned)
                or (links + pinyin) * 2 > len(texts)
                or _repeats(texts)
            ):
                continue
            # A sentence is the example's.
            length = min(median(len(text) for text in texts), 100) / 100
            scores[place] = (
                len(texts) / len(cleaned) - length + _score_name(name, _MEANING_YES, _MEANING_NO)
            )
        return scores

    def _is_pinyin_of(self, text: str, word_readings: set[str]) -> bool:
        """True for the word's pinyin, or a whole sentence of it."""
        without_chinese = re.sub(r"[\u3400-\u9fff]", "", text)
        return (
            self._reader.is_toned_pinyin(text)
            or self._reader.letters(without_chinese) in word_readings
        )


def _best_first(scores: dict[int, float]) -> tuple[int, ...]:
    return tuple(sorted(scores, key=lambda place: (-scores[place], place)))


def _repeats(texts: list[str]) -> bool:
    return len(texts) >= 6 and len(set(texts)) * 3 < len(texts)


def _score_name(name: str, yes: re.Pattern, no: re.Pattern) -> float:
    return -1 if no.search(name) else 0.5 if yes.search(name) else 0
