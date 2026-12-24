"""A note you already have for a word."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class OwnedCard:
    """One of your notes, with what the panel says about it."""

    # Which of the word's readings it is for; None if it doesn't say.
    readings: tuple[str, ...] | None
    deck: str  # the deck that holds all of its cards
    tags: tuple[str, ...]
    state: str  # "new", "suspended" or "studied"
    new_cards: tuple[int, ...]
    place: int  # position among new cards

    @staticmethod
    def for_reading(owned: Sequence[OwnedCard], pinyin: str, likely: bool) -> OwnedCard | None:
        """The best of the ``owned`` for one reading: they come with the most useful first.

        One that doesn't say its reading counts for the ``likely`` reading.
        """
        same = [card for card in owned if card.readings and pinyin in card.readings]
        unsaid = [card for card in owned if likely and card.readings is None]
        return next(iter(same or unsaid), None)
