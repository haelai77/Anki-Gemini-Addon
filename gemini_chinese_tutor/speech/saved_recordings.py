"""Keeps recordings on disk, so that a sentence is made only once."""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import shutil
from collections.abc import Hashable
from pathlib import Path

LIMIT = 100_000_000  # bytes: some 19 minutes. The ones you haven't heard for longest go first
_ROOM = 0.9  # how full it is after that, so that it isn't needed for every new one


class SavedRecordings:
    """A folder with a file for each sentence: a line of JSON about it, then the sound."""

    def __init__(self, folder: Path, limit: int = LIMIT) -> None:
        self._folder = folder
        self._limit = limit
        self._size: int | None = None

    @property
    def size(self) -> int:
        """How much room they take up, in bytes."""
        if self._size is None:
            self._size = sum(size for _, size, _ in self._files())
        return self._size

    def load(self, key: Hashable) -> tuple[bytes, dict] | None:
        """The sound and what was saved about it, or None."""
        file = self._file(key)
        try:
            about, wav = file.read_bytes().split(b"\n", 1)
            os.utime(file)  # it was used today
            return wav, json.loads(about)
        except (OSError, ValueError):
            return None

    def save(self, key: Hashable, wav: bytes, about: dict) -> None:
        """Without room on the disk nothing is kept, and it is made again the next time."""
        file = self._file(key)
        part = file.with_suffix(".part")
        size = self.size
        try:
            size -= file.stat().st_size if file.exists() else 0  # a damaged one
            self._folder.mkdir(parents=True, exist_ok=True)
            part.write_bytes(json.dumps(about).encode() + b"\n" + wav)
            part.replace(file)
            self._size = size + file.stat().st_size
        except OSError:
            with contextlib.suppress(OSError):  # the folder may not even exist
                part.unlink()
            return
        if self._size > self._limit:
            self._make_room()

    def clear(self) -> None:
        shutil.rmtree(self._folder, ignore_errors=True)
        self._size = None  # count again: Windows keeps a file that is in use

    def _make_room(self) -> None:
        self._size = None
        size = self.size
        for _, file_size, file in sorted(self._files()):
            if size <= self._limit * _ROOM:
                break
            file.unlink(missing_ok=True)
            size -= file_size
        self._size = size

    def _file(self, key: Hashable) -> Path:
        return self._folder / (hashlib.sha256(repr(key).encode()).hexdigest()[:32] + ".sound")

    def _files(self) -> list[tuple[float, int, Path]]:
        """When each was last used, its size and where it is."""
        try:
            with os.scandir(self._folder) as entries:
                return [
                    (entry.stat().st_mtime, entry.stat().st_size, Path(entry.path))
                    for entry in entries
                ]
        except OSError:  # there is no folder yet
            return []
