"""Notices when you are going through your cards too quickly to practise."""

from __future__ import annotations

import time
from collections.abc import Callable

QUICK_SECONDS = 10  # a card you leave sooner than this was a quick one; also said in panel.js
QUICK_CARDS = 3  # this many quick ones in a row means you are only reviewing


class ReviewPace:
    """Counts quick cards in a row. Staying on a card starts the count again."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._shown_at: float | None = None
        self._quick_cards = 0

    @property
    def is_quick(self) -> bool:
        return self._quick_cards >= QUICK_CARDS

    @property
    def has_stayed(self) -> bool:
        """Whether you have been on this card long enough for it not to be a quick one."""
        return self._shown_at is not None and self._clock() - self._shown_at >= QUICK_SECONDS

    def next_card(self) -> None:
        """Another card is shown."""
        left_early = self._shown_at is not None and not self.has_stayed
        self._quick_cards = self._quick_cards + 1 if left_early else 0
        self._shown_at = self._clock()

    def slow_down(self) -> None:
        """You are taking your time again."""
        self._quick_cards = 0
