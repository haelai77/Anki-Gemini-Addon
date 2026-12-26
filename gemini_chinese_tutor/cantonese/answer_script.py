"""Shows corrections of a Cantonese answer in the characters that you typed."""

from __future__ import annotations

import html
from difflib import SequenceMatcher
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .cantonese import Cantonese

# People type a Cantonese word with whatever character sounds the same. Gemini is told that this is
# no mistake, and lists it all the same.
_USUAL_SPELLINGS = str.maketrans("俾比黎既地左依Dd", "畀畀嚟嘅哋咗而啲啲")


class AnswerScript:
    """Has what ``Feedback`` needs of a language, as ``Mandarin`` does.

    Everything is compared in traditional characters, and turned into simplified ones only to be
    shown, because the readings need the traditional ones.
    """

    def __init__(self, cantonese: Cantonese, answer: str) -> None:
        self._cantonese = cantonese
        self.cleaner = cantonese.cleaner
        self.is_simplified = cantonese.dictionary.traditional(answer) != answer

    def in_traditional(self, answer: str, reply: dict) -> tuple[str, dict]:
        """Your answer and Gemini's corrections, written the same way wherever they agree."""
        clean = self.cleaner.clean
        corrected = clean(str(reply.get("corrected") or ""))
        answer = self._spelled_like(self._cantonese.dictionary.traditional(answer), corrected)
        mistakes = []
        for mistake in reply.get("mistakes") or []:
            better = self._spelled_like(clean(str(mistake.get("better") or "")), corrected)
            wrote = self._spelled_like(clean(str(mistake.get("wrote") or "")), better)
            wrote = self._spelled_like(wrote, answer)
            mistakes.append({**mistake, "wrote": wrote, "better": better})
        return answer, {**reply, "corrected": corrected, "mistakes": mistakes}

    def ruby_html(self, text: str, choices=(), dropped=None, **marks) -> str:
        """The text with jyutping above it. ``choices`` are for Mandarin only."""
        shown = {place: self._shown(gone) for place, gone in (dropped or {}).items()}
        return self._cantonese.ruby_html(text, self.is_simplified, shown, **marks)

    def plain_html(self, text) -> str:
        return html.escape(self._shown(self.cleaner.clean(str(text or ""))))

    def _shown(self, text: str) -> str:
        return self._cantonese.shown(text, self.is_simplified)

    def _spelled_like(self, text: str, other: str) -> str:
        """``text`` with its words written as in ``other``: 裏 or 裡, 鍾 or 鐘, 嚟 or 黎. Otherwise
        they would look like corrections."""
        same, others = (
            self._cantonese.dictionary.simplified(one).translate(_USUAL_SPELLINGS)
            for one in (text, other)
        )
        matcher = SequenceMatcher(None, same, others, False)
        chars = list(text)
        for start, other_start, size in matcher.get_matching_blocks():
            chars[start : start + size] = other[other_start : other_start + size]
        return "".join(chars)
