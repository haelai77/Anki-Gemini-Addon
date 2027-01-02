"""CC-CEDICT, the dictionary that meanings and most readings come from."""

from __future__ import annotations

import json
import re
from functools import cached_property, lru_cache

from ..vendored_packages import VendoredPackages
from .pinyin_spelling import PinyinSpelling

LONGEST_MEANING = 170
BRIEF_MEANING = 90  # when the popup lists several readings
_VARIANT = re.compile(r"(?:old )?variant of ")
_VARIANT_OF = r" \((?:old )?variant of {} \([^)]*\)\)"  # stupid (variant of 呆 (dāi))
# Not a reading of its own, or not one that is met today.
_MINOR = re.compile(r"\(?(see |(old )?variant of|erhua|used in|old\)|literary\)|archaic\)|dialect\)|Tw\))")


class Cedict:
    """The dictionary's words. The files are large, so they are read when first needed."""

    @cached_property
    def entries(self) -> dict[str, list[list[str]]]:
        """Each word's [pinyin, meaning] pairs, most useful first."""
        return self._load("cedict.json")

    @cached_property
    def phrases(self) -> dict[str, str]:
        """One reading for each word, from a separate list."""
        return self._load("cedict_phrases.json")

    @cached_property
    def common_readings(self) -> dict[str, str]:
        """The most common reading of a character that has several, if one clearly wins."""
        return self._load("common_readings.json")

    @staticmethod
    def _load(file_name: str) -> dict:
        return json.loads((VendoredPackages.FOLDER / file_name).read_text(encoding="utf-8"))

    @lru_cache(maxsize=8192)
    def readings_of(self, word: str) -> tuple[str, ...]:
        """The different readings a word really has today, most useful first."""
        found = [
            reading
            for reading, meaning in self.entries.get(word, [])
            if not reading[:1].isupper()
            and len(reading.split()) == len(word)
            and not _MINOR.match(meaning)
        ]
        return tuple(dict.fromkeys(found))

    def only_reading(self, word: str) -> list[str] | None:
        """The word's reading, if the dictionary gives it a single one.

        A name doesn't count (Sūn zǐ, who wrote The Art of War, is not 孙子 "grandson"), unless
        it is a different sound: 明朝.
        """
        readings = self.readings_of(word)
        if len(readings) != 1:
            return None
        only = readings[0].lower().split()
        for reading, _ in self.entries[word]:
            name = reading.lower().split()
            if (
                reading[:1].isupper()
                and len(name) == len(only)
                and any(map(PinyinSpelling.really_differ, name, only))
            ):
                return None
        return only

    @staticmethod
    def shorten(meaning: str, limit: int = LONGEST_MEANING) -> str:
        """A meaning that fits in the popup: whole parts only, and no "variant of"."""
        parts = list(dict.fromkeys(re.split(r";\s*", meaning)))
        meaning = "; ".join([part for part in parts if not _VARIANT.match(part)] or parts)
        if len(meaning) <= limit:
            return meaning
        start = meaning[:limit]
        if ";" in start:
            return start.rsplit(";", 1)[0].rstrip() + "; …"
        return start.rsplit(" ", 1)[0].rstrip(",") + " …"

    def lengths(self, word: str, meaning: str) -> dict[str, str]:
        """The meaning in full, and shorter for when several readings share the popup.

        A traditional form of ``word`` that looks the same in simplified characters is listed as
        a variant of ``word`` itself. That says nothing, so it is left out."""
        meaning = re.sub(_VARIANT_OF.format(re.escape(word)), "", meaning)
        return {"meaning": self.shorten(meaning), "brief": self.shorten(meaning, BRIEF_MEANING)}
