"""Puts right what Gemini writes when it is asked for Cantonese."""

from __future__ import annotations

import re

from .cantonese_dictionary import CantoneseDictionary

_SOUND = r"(?:(?:[gk]w?|ng|[bpmfdtnlhwzcsj])?(?:aa?|oe?|eo?|yu|u|i)(?:ng|[iumnptk])?|m|ng)[1-6]"
_JYUTPING = re.compile(rf"\s*[(（]\s*{_SOUND}(?:\s*{_SOUND})*\s*[)）]|\s*\b{_SOUND}(?:\s+{_SOUND})*\b")


class CantoneseCleaner:
    """Keeps to the promise that characters are traditional and jyutping is from a dictionary."""

    def __init__(self, dictionary: CantoneseDictionary) -> None:
        self._dictionary = dictionary

    def clean(self, text: str) -> str:
        """Gemini's Cantonese in traditional characters, without any jyutping of its own."""
        return self._dictionary.traditional(_JYUTPING.sub("", text).strip())
