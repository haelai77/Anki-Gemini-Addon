"""Compares your answer with a corrected one, character by character."""

from __future__ import annotations

import re
from difflib import SequenceMatcher

from .pinyin_tools import HANZI


def same_sentence(a: str, b: str) -> bool:
    """True if they differ only in punctuation and spaces."""
    return re.sub(r"[\W_]", "", a) == re.sub(r"[\W_]", "", b)


def match_fixes(
    answer: str, corrected: str, fixes: list[tuple[str, str]], model_answer: str
) -> str:
    """``corrected``, made to agree with the list of fixes.

    A listed fix that was not made is made. Changes to what was already right are undone:
    Gemini sometimes polishes more than the mistakes it lists. A change is undone only if no
    fix mentions it and the model answer uses your own words in the same place. Other
    unlisted changes stay, because Gemini's list is often incomplete.
    """
    answer = re.sub(r"(?<=[^\x00-\x7f])\s+", "", answer)  # spaces between Chinese sentences
    for wrote, better in fixes:
        if len(wrote) > 1 and wrote in answer and corrected.count(wrote) == 1:
            if better not in corrected and HANZI.search(better) and not re.search("[a-z]", better):
                corrected = corrected.replace(wrote, better)
    # The marks stand for the start and end, so that a missing last sentence is not "the same".
    model = "^^" + "".join(HANZI.findall(model_answer)) + "$$"
    listed = [
        (start, start + len(wrote))
        for wrote, _ in fixes
        for start in range(len(answer))
        if wrote and answer.startswith(wrote, start)
    ]
    result = ""
    for kind, a, b, c, d in SequenceMatcher(None, answer, corrected, False).get_opcodes():
        if kind != "equal" and HANZI.search(answer[a:b] + corrected[c:d]):
            before = ["^", "^", *HANZI.findall(answer[:a])][-2:]
            after = [*HANZI.findall(answer[b:]), "$", "$"][:2]
            yours = "".join([*before, *HANZI.findall(answer[a:b]), *after])
            if yours in model and not any(a <= end and b >= start for start, end in listed):
                result += answer[a:b]
                continue
        result += corrected[c:d]
    return result


def changes(before: str, after: str) -> tuple[list[tuple[int, int]], dict[int, str]]:
    """What turned ``before`` into ``after``, ignoring punctuation.

    Returns the (start, end) spans of ``after`` that are new, and the characters that were
    simply dropped, keyed by the place in ``after`` where they used to be.
    """
    new: list[tuple[int, int]] = []
    dropped: dict[int, str] = {}
    matcher = SequenceMatcher(None, before, after, False)
    for kind, old_start, old_end, start, end in matcher.get_opcodes():
        if kind == "equal":
            continue
        if HANZI.search(after[start:end]):
            if new and start - new[-1][1] <= 1 and new[-1][1] not in dropped:
                start = new.pop()[0]
            new.append((start, end))
        elif gone := "".join(HANZI.findall(before[old_start:old_end])):
            dropped[start] = gone
    return new, dropped
