"""You: the words you have studied and your HSK level."""

from __future__ import annotations

import time
from collections.abc import Callable

from anki.errors import SearchError
from aqt import mw
from aqt.utils import tooltip

from ..settings.settings import Settings
from .hsk_level_detector import HskLevelDetector
from .studied_word import StudiedWord
from .vocabulary import Vocabulary

KNOWN_SECONDS = 600  # how old the list of known words may be for an automatic text


class Learner:
    """What your collection says about you. It is read again by ``refresh``."""

    def __init__(self, no_words: Vocabulary, settings: Settings, fields_for: Callable) -> None:
        """``no_words`` is an empty vocabulary to start from. ``fields_for`` gives the
        ``CardFields`` to read for a note type's id."""
        self._no_words = no_words
        self._settings = settings
        self._fields_for = fields_for
        self._level_detector = HskLevelDetector()
        self._refreshed_at = 0.0
        self.vocabulary = no_words
        self.detected_hsk: int | None = None

    @property
    def hsk(self) -> int:
        """Your HSK level: worked out, or the one you chose."""
        chosen = self._settings.get("hsk_level")
        return (self.detected_hsk or chosen) if self._settings.get("hsk_auto") else chosen

    @property
    def is_out_of_date(self) -> bool:
        return time.monotonic() - self._refreshed_at > KNOWN_SECONDS

    def refresh(self) -> None:
        """Look through your collection. This takes a moment."""
        try:
            studied = StudiedWord.find_all(
                mw.col, self._settings.get("known_words_search"), self._fields_for
            )
        except SearchError:  # a typing mistake in the config: keep the words from before
            tooltip(
                "Anki can't read the search in “known_words_search”. Correct it in the "
                "add-on's Config window.",
                period=8000,
            )
        else:
            known = frozenset(word.hanzi for word in studied if word.counts_as_known())
            self.vocabulary = self._no_words.with_words(known)
        self.detected_hsk = self._level_detector.detect(mw.col)
        self._refreshed_at = time.monotonic()
