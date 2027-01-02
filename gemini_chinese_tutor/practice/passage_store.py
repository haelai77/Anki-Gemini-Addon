"""Keeps texts already written for each card, so revisiting one costs no quota."""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

# Anki keeps user_files when the add-on is updated.
PASSAGES_FILE = Path(__file__).parents[1] / "user_files" / "passages.json"
KEEP = 5  # texts for each note
SENTENCE_END = re.compile(r"[。！？!?]+")


class PassageStore:
    """The saved texts, as Gemini gave them, by note."""

    def __init__(self, file: Path = PASSAGES_FILE) -> None:
        self.file = file
        try:
            self._passages: dict[str, list[dict]] = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self._passages = {}
        self._changed = False  # since the last save

    def all_for(self, note_id: int) -> list[dict]:
        return self._passages.get(str(note_id), [])

    def for_word(self, note_id: int, word: str) -> list[dict]:
        """The note's saved texts, without those written for another of its fields."""
        return [
            passage for passage in self.all_for(note_id) if passage.get("word", word) == word
        ]

    def with_sentences(self, note_id: int, word: str, sentences: int) -> list[dict]:
        """Those of this length: the number that Gemini was asked for. Older texts don't
        say, so their sentences are counted."""
        return [
            passage
            for passage in self.for_word(note_id, word)
            if passage.get("sentences", len(SENTENCE_END.findall(passage["chinese"]))) == sentences
        ]

    def add(self, note_id: int, passage: dict) -> None:
        self._passages[str(note_id)] = [*self.all_for(note_id), passage][-KEEP:]
        self.save()

    def save_later(self) -> None:
        """One of the texts has changed, but not so much that it has to be saved at once."""
        self._changed = True

    def save_if_changed(self) -> None:
        if self._changed:
            self.save()

    def save(self) -> None:
        """Call this after changing one of the texts."""
        self.file.parent.mkdir(exist_ok=True)
        temporary = self.file.with_suffix(".tmp")
        temporary.write_text(json.dumps(self._passages, ensure_ascii=False), encoding="utf-8")
        for _ in range(5):
            try:
                temporary.replace(self.file)
                self._changed = False
                return
            except PermissionError:  # Windows: a virus scanner may have it open for a moment
                time.sleep(0.05)
        # Still in memory, so the next save includes it.
