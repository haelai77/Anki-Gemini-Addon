"""Hints for a text, taken from its model answer, so they cost no request."""

from __future__ import annotations

import re
from collections.abc import Collection

from ..mandarin.ruby_renderer import RubyRenderer
from ..mandarin.syllable import Syllable

MOST_WORDS = 8
SHARE = 3  # a third of each sentence is given away
SENTENCE = re.compile(r"[^。！？!?；;\n]+")
CLOSING = "”’」』）) "  # left over from the sentence before
# 我们, 這個, 佢哋: words made only of these need no hint.
PLAIN = set("我你您他她它们咱这那个是的" "佢哋呢嗰個係嘅")


class Hints:
    """Gives away a little more each time: first some words, then how each sentence starts."""

    def __init__(
        self, answer: str, spans: list[tuple[int, int]], syllables: list[Syllable]
    ) -> None:
        """``spans`` are where its words are, and ``syllables`` its characters as they are shown."""
        self._answer = answer
        self._spans = spans
        self._syllables = syllables

    def steps(self, word: str, new: Collection[tuple[int, int]] = ()) -> list[dict]:
        """Every hint there is, as a kind, a title and pieces of HTML.

        ``word`` is on the card already. ``new`` is where the words you haven't studied are.
        """
        steps = [
            ("useful", "Words you could use", self._useful_words(word, new)),
            ("starts", "How it starts", self._beginnings()),
        ]
        return [
            {"kind": kind, "title": title, "html": [self._html(*span) for span in spans]}
            for kind, title, spans in steps
            if spans
        ]

    def _useful_words(
        self, word: str, new: Collection[tuple[int, int]]
    ) -> list[tuple[int, int]]:
        """New words first, then longer ones: 的 or 我 would be no help."""
        first_places: dict[str, tuple[int, int]] = {}
        longer = [
            (start, end)
            for start, end in self._spans
            if end - start > 1 and not PLAIN.issuperset(self._answer[start:end])
        ]
        for start, end in [*new, *longer]:
            covered = any(a <= start and end <= b for a, b in first_places.values())
            if self._answer[start:end] != word and not covered:
                first_places.setdefault(self._answer[start:end], (start, end))
        return sorted(list(first_places.values())[:MOST_WORDS])

    def _beginnings(self) -> list[tuple[int, int]]:
        """The first words of each sentence, but never a whole one."""
        found = []
        for sentence in SENTENCE.finditer(self._answer):
            end = sentence.end()
            start = end - len(sentence.group().lstrip(CLOSING))
            ends = [b for a, b in self._spans if start <= a and b <= end][:-1]
            enough = start + (end - start) // SHARE
            if ends:
                found.append((start, next((b for b in ends if b >= enough), ends[-1])))
        return found

    def _html(self, start: int, end: int) -> str:
        """Read as it is in the whole text."""
        syllables = self._syllables[start:end]
        return RubyRenderer(lambda _: syllables).render(self._answer[start:end])
