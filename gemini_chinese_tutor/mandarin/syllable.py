"""One character of a text with its reading, and what counts as a Chinese character."""

from __future__ import annotations

import re
from dataclasses import dataclass

HANZI = re.compile(r"[\u3400-\u9fff]")
# One Chinese character, or a whole English phrase: "I don't know". No other punctuation.
PIECE = re.compile(r"[\u3400-\u9fff]|[^\W_\u3400-\u9fff]+(?:[ '’-][^\W_\u3400-\u9fff]+)*")


@dataclass(frozen=True)
class Syllable:
    """A character and how it is read: in pinyin, or in jyutping for Cantonese."""

    char: str
    pinyin: str = ""  # empty for punctuation, Latin letters, digits
    sure: bool = True
    word: str = ""  # the word it is part of
