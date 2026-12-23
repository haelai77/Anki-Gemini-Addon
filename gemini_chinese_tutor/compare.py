"""Compares your answer with a corrected one, character by character."""

from __future__ import annotations

import re
from difflib import SequenceMatcher

from .pinyin_tools import HANZI, PIECE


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
            english = re.search("[A-Za-z]", answer[a:b])  # never right to leave in
            if yours in model and not english and not any(a <= end and b >= start for start, end in listed):
                result += answer[a:b]
                continue
        result += corrected[c:d]
    return result


def changes(before: str, after: str) -> tuple[list[tuple[int, int]], dict[int, str]]:
    """What turned ``before`` into ``after``, ignoring punctuation.

    Returns the (start, end) spans of ``after`` that are new, and the characters that were
    dropped or replaced, keyed by the place in ``after`` where they used to be. English
    words count too: learners write one when they don't know the Chinese.
    """
    new: list[tuple[int, int]] = []
    dropped: dict[int, str] = {}
    matcher = SequenceMatcher(None, before, after, False)
    for kind, old_start, old_end, start, end in matcher.get_opcodes():
        if kind == "equal":
            continue
        gone = before[old_start:old_end] if PIECE.search(before[old_start:old_end]) else ""
        if first := HANZI.search(after[start:end]):
            start += first.start()  # past any punctuation, so both stand side by side
            new.append((start, end))
        if gone:
            dropped[start] = gone
    return new, dropped
