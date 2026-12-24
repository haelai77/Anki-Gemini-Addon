"""Keeps texts already written for each card, so revisiting one costs no quota."""

from __future__ import annotations

import json
import time
from pathlib import Path

FILE = Path(__file__).parent / "user_files" / "passages.json"  # Anki keeps user_files on update
KEEP = 5


class Passages:
    def __init__(self, file: Path = FILE) -> None:
        self.file = file
        try:
            self.data: dict[str, list[dict]] = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.data = {}

    def all(self, note_id: int) -> list[dict]:
        return self.data.get(str(note_id), [])

    def add(self, note_id: int, passage: dict) -> None:
        self.data[str(note_id)] = [*self.all(note_id), passage][-KEEP:]
        self.save()

    def save(self) -> None:
        self.file.parent.mkdir(exist_ok=True)
        temporary = self.file.with_suffix(".tmp")
        temporary.write_text(json.dumps(self.data, ensure_ascii=False), encoding="utf-8")
        for _ in range(5):
            try:
                temporary.replace(self.file)
                return
            except PermissionError:  # Windows: a virus scanner may have it open for a moment
                time.sleep(0.05)
        # Still in memory, so the next save includes it.
