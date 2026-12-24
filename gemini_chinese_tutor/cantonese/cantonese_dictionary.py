"""Cantonese words and meanings (CC-Canto), and simplified and traditional characters."""

from __future__ import annotations

import json
from functools import cached_property

from ..mandarin.cedict import Cedict
from ..vendored_packages import VendoredPackages

# In simplified text these stand for a Cantonese word more often than for themselves.
_LOOSE = {"系": "係", "里": "裏", "后": "後"}


class CantoneseDictionary:
    """What is known about Cantonese words. The file is large, so it is read when first needed."""

    def __init__(self, cedict: Cedict) -> None:
        self._cedict = cedict

    @cached_property
    def _data(self) -> dict:
        file = VendoredPackages.FOLDER / "cantonese.json"
        return json.loads(file.read_text(encoding="utf-8"))

    def load(self) -> None:
        self._data  # looking at it once loads the file

    def is_word(self, text: str) -> bool:
        return text in self._data["words"] or self.simplified(text) in self._cedict.entries

    def entries_for(self, word: str) -> list[list[str]]:
        """[jyutping, meaning] pairs. A word shared with Mandarin may only be in CC-CEDICT."""
        return self._data["words"].get(word, [])

    def simplified(self, text: str) -> str:
        table = self._data["simplified"]
        return "".join(table.get(char, char) for char in text)

    def traditional(self, text: str) -> str:
        """The text with any simplified characters put right. Good text is left alone."""
        only_simplified, table = self._data["only_simplified"], self._data["traditional"]
        if not set(text) & set(only_simplified):
            return text
        parts, place = [], 0
        while place < len(text):
            for size in range(min(6, len(text) - place), 0, -1):
                part = text[place : place + size]
                if size > 1 and part in table:
                    parts.append(table[part])
                    break
            else:
                size, char = 1, text[place]
                parts.append(table[char] if char in only_simplified else _LOOSE.get(char, char))
            place += size
        return "".join(parts)
