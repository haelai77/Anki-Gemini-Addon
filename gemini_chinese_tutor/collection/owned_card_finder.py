"""Finds the cards you already have for a word, so that it isn't added twice."""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence

from ..mandarin.pinyin_spelling import PinyinSpelling
from .field_text_reader import FieldTextReader
from .hsk_level_detector import HskLevelDetector
from .owned_card import OwnedCard

SUSPENDED = -1
HIDDEN_TAGS = {"leech", "marked"}  # Anki's own
MOST_USEFUL_FIRST = ("studied", "new", "suspended")


class OwnedCardFinder:
    """Searches your collection for a word."""

    def __init__(self, fields_for: Callable) -> None:
        """``fields_for`` gives the ``CardFields`` to read for a note type's id."""
        self._fields_for = fields_for

    def find(
        self, collection, word: str, readings: Sequence[str], near: str = ""
    ) -> list[OwnedCard]:
        """Your notes for ``word``, the most useful first.

        ``readings`` are the ways to read it. ``near`` is the deck you are studying: a card close
        to it is better than one in an old or archived deck.
        """
        found = []
        for note_id, note_type_id, tags, fields in collection.db.all(
            # The characters may have formatting between them, such as a colour for each tone.
            "select id, mid, tags, flds from notes where flds like ?",
            f"%{'%'.join(word)}%",
        ):
            values = fields.split("\x1f")
            if not self._is_for_word(note_type_id, values, word):
                continue
            given = self.readings_in(values, readings)
            if owned := self._describe(collection, note_id, tags, given):
                found.append(owned)
        return sorted(
            found,
            key=lambda card: (
                MOST_USEFUL_FIRST.index(card.state),
                -len(_common_decks(card.deck, near)),
                _hsk_level(card),
                card.place,
            ),
        )

    def _is_for_word(self, note_type_id: int, values: Sequence[str], word: str) -> bool:
        card_fields = self._fields_for(note_type_id)
        if card_fields.read(values)[0] == word:
            return True
        # The word field may give several words: 爸爸/爸.
        return any(
            word in re.split(r"[\s/;,、，；|]+", FieldTextReader.plain_text(values[place]))
            for place in card_fields.word[:1]
        )

    @staticmethod
    def _describe(
        collection, note_id: int, tags: str, readings: tuple[str, ...] | None
    ) -> OwnedCard | None:
        """None if the note has no cards."""
        cards = collection.db.all(
            "select id, case when odid then odid else did end, type, queue, "
            "case when odid then odue else due end from cards where nid = ?",
            note_id,
        )
        if not cards:
            return None
        new = [
            (card_id, place)
            for card_id, _, card_type, queue, place in cards
            if card_type == 0 and queue != SUSPENDED
        ]
        is_studied = any(card_type for _, _, card_type, _, _ in cards)
        return OwnedCard(
            readings=readings,
            deck=_shared_deck([collection.decks.name(deck_id) for _, deck_id, *_ in cards]),
            tags=tuple(tag for tag in tags.split() if tag.lower() not in HIDDEN_TAGS),
            state="studied" if is_studied else "new" if new else "suspended",
            new_cards=tuple(card_id for card_id, _ in new),
            place=min((place for _, place in new), default=0),
        )

    @staticmethod
    def readings_in(values: Sequence[str], readings: Sequence[str]) -> tuple[str, ...] | None:
        """The readings that the note's fields give: none if it has another, None if it doesn't say.

        A light tone may be written in full: dōngxī counts for dōng xi, and also for dōng xī.
        """
        without_tones = PinyinSpelling.without_tones
        written = [PinyinSpelling.joined(part) for value in values for part in _parts(value)]
        found = tuple(
            reading
            for reading in readings
            if any(PinyinSpelling.is_same_reading(part, reading) for part in written)
        )
        if found:
            return found
        letters = {without_tones(PinyinSpelling.joined(reading)) for reading in readings}
        if any(without_tones(part) in letters for part in written) or len(letters) < 2:
            return None  # the same letters with other tones, or only one way to read it
        longest = max(map(len, letters)) + 2
        has_other_reading = any(
            without_tones(part) != part and part.isalpha() and len(part) <= longest
            for part in written
        )
        return () if has_other_reading else None


def _parts(value: str) -> list[str]:
    parts = re.split(r"[;/,，；、()（）|\[\]]", FieldTextReader.plain_text(value))
    return [part for part in parts if part.strip()]


def _common_decks(first: str, second: str) -> list[str]:
    """The decks that both are in."""
    common = []
    for a, b in zip(first.split("::"), second.split("::")):
        if a != b:
            break
        common.append(a)
    return common


def _shared_deck(decks: Sequence[str]) -> str:
    """HSK 4 for cards in HSK 4::Reading and HSK 4::Writing."""
    shared = decks[0]
    for deck in decks[1:]:
        shared = "::".join(_common_decks(shared, deck))
    return shared or decks[0]


def _hsk_level(card: OwnedCard) -> int:
    levels = map(HskLevelDetector.level_in, (*card.tags, card.deck))
    return min(filter(None, levels), default=99)
