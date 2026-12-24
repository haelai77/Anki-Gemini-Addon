"""Compares your answer with a corrected one, character by character."""

from __future__ import annotations

import re
from difflib import SequenceMatcher

from ..mandarin.syllable import HANZI, PIECE


class AnswerComparer:
    """Holds your answer, to compare other sentences with it."""

    def __init__(self, answer: str) -> None:
        self.answer = answer

    @staticmethod
    def same_sentence(first: str, second: str) -> bool:
        """True if they differ only in punctuation and spaces."""
        return re.sub(r"[\W_]", "", first) == re.sub(r"[\W_]", "", second)

    def match_fixes(self, corrected: str, fixes: list[tuple[str, str]], model_answer: str) -> str:
        """``corrected``, made to agree with the list of fixes, which are (wrote, better).

        A listed fix that was not made is made. Changes to what was already right are undone:
        Gemini sometimes polishes more than the mistakes it lists. A change is undone only if no
        fix mentions it and the model answer uses your own words in the same place. Other
        unlisted changes stay, because Gemini's list is often incomplete.
        """
        # Without the spaces between Chinese sentences.
        answer = re.sub(r"(?<=[^\x00-\x7f])\s+", "", self.answer)
        corrected = _make_missing_fixes(answer, corrected, fixes)
        # The marks stand for the start and end, so that a missing last sentence is not "the same".
        model = "^^" + "".join(HANZI.findall(model_answer)) + "$$"
        listed = [
            (start, start + len(wrote))
            for wrote, _ in fixes
            for start in range(len(answer))
            if wrote and answer.startswith(wrote, start)
        ]
        result = ""
        matcher = SequenceMatcher(None, answer, corrected, False)
        for kind, old_start, old_end, start, end in matcher.get_opcodes():
            yours, theirs = answer[old_start:old_end], corrected[start:end]
            if kind != "equal" and HANZI.search(yours + theirs):
                before = ["^", "^", *HANZI.findall(answer[:old_start])][-2:]
                after = [*HANZI.findall(answer[old_end:]), "$", "$"][:2]
                in_place = "".join([*before, *HANZI.findall(yours), *after])
                english = re.search("[A-Za-z]", yours)  # never right to leave in
                is_listed = any(
                    old_start <= last and old_end >= first for first, last in listed
                )
                if in_place in model and not english and not is_listed:
                    result += yours
                    continue
            result += theirs
        return result

    def changes(self, corrected: str) -> tuple[list[tuple[int, int]], dict[int, str]]:
        """What turned your answer into ``corrected``, ignoring punctuation.

        Returns the (start, end) spans of ``corrected`` that are new, and the characters that were
        dropped or replaced, keyed by the place in ``corrected`` where they used to be. English
        words count too: learners write one when they don't know the Chinese.
        """
        new: list[tuple[int, int]] = []
        dropped: dict[int, str] = {}
        matcher = SequenceMatcher(None, self.answer, corrected, False)
        for kind, old_start, old_end, start, end in matcher.get_opcodes():
            if kind == "equal":
                continue
            gone = self.answer[old_start:old_end]
            if first := HANZI.search(corrected[start:end]):
                start += first.start()  # past any punctuation, so both stand side by side
                new.append((start, end))
            if PIECE.search(gone):
                dropped[start] = gone
        return new, dropped


def _make_missing_fixes(answer: str, corrected: str, fixes: list[tuple[str, str]]) -> str:
    """Make the fixes that Gemini listed but forgot to make."""
    for wrote, better in fixes:
        if len(wrote) > 1 and wrote in answer and corrected.count(wrote) == 1:
            in_chinese = HANZI.search(better) and not re.search("[a-z]", better)
            if better not in corrected and in_chinese:
                corrected = corrected.replace(wrote, better)
    return corrected
