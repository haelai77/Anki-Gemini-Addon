"""Offline word lookup for the hover popup (CC-CEDICT, no AI)."""

from __future__ import annotations

import re

from .cedict import Cedict
from .pinyin_annotator import PinyinAnnotator
from .pinyin_spelling import PinyinSpelling
from .syllable import HANZI, Syllable

# A literary reading with several meanings, such as 号 hào, is usually an everyday one too.
_RARE = re.compile(r"colloquial reading for|used in|\(literary\)[^;]*(?:;[^;]*)?$")

# The dictionary only calls these variants. Most variants are rare, so the popup leaves them out, but
# people really write these.
_ALSO_MEANS = {"呆": "to stay (same as 待)"}


class WordLookup:
    """Finds a word's reading and meaning."""

    def __init__(self, cedict: Cedict, annotator: PinyinAnnotator) -> None:
        self._cedict = cedict
        self._annotator = annotator

    def look_up(self, text: str, index: int, choices=()) -> dict | None:
        """Describe the word covering ``text[index]``, using the sentence for its reading."""
        if not 0 <= index < len(text) or not HANZI.match(text[index]):
            return None
        syllables = self._annotator.annotate(text, choices)
        if len(syllables) != len(text):
            return None
        spans = self._annotator.word_spans(text)
        start, end = next((start, end) for start, end in spans if start <= index < end)
        start, end = self._known_part(text, start, end, index)
        return self._describe(syllables, start, end)

    def look_up_word(self, sentence: str, word: str, choices=(), start: int | None = None) -> dict:
        """The same for ``word`` as it is read in ``sentence``, even inside a longer word."""
        if start is None:
            start = sentence.index(word)
        syllables = self._annotator.annotate(sentence, choices)
        return self._describe(syllables, start, start + len(word))

    def _describe(self, syllables: list[Syllable], start: int, end: int) -> dict:
        here = syllables[start:end]
        word = "".join(syllable.char for syllable in here)
        reading = " ".join(syllable.pinyin for syllable in here)
        plain = _letters(reading)

        def closeness(entry: list[str]) -> tuple[bool, bool, bool]:
            # Same tones first, then the same but for a neutral tone (hǎo chù, hǎo chu), then
            # same letters.
            listed = entry[0]
            return listed.lower() != reading, not _agree(listed, reading), _letters(listed) != plain

        ranked = sorted(self._cedict.entries.get(word, []), key=closeness)
        matched = [entry for entry in ranked if _letters(entry[0]) == plain]
        best = matched[0] if matched else (ranked[0] if ranked else None)
        others = [
            entry
            for entry in ranked
            if entry is not best and not entry[0][:1].isupper() and not _RARE.match(entry[1])
        ]
        return {
            "word": word,
            "start": start,
            "length": end - start,
            "pinyin": reading,
            "sure": all(syllable.sure for syllable in here),
            "common": self._is_common(word, reading),
            **self._cedict.lengths(word, _with_everyday_use(word, best[1]) if best else ""),
            "others": [
                {
                    "pinyin": pinyin,
                    "common": self._is_common(word, pinyin),
                    **self._cedict.lengths(word, meaning),
                }
                for pinyin, meaning in others[:3]
            ],
        }

    def _is_common(self, word: str, pinyin: str) -> bool:
        """True if this is by far the most common reading of a character that has several."""
        return self._cedict.common_readings.get(word) == pinyin

    def _known_part(self, text: str, start: int, end: int, index: int) -> tuple[int, int]:
        """The longest dictionary word inside text[start:end] that covers index."""
        for size in range(end - start, 1, -1):
            for first in range(max(start, index - size + 1), min(index, end - size) + 1):
                if text[first : first + size] in self._cedict.entries:
                    return first, first + size
        return index, index + 1


def _agree(listed: str, reading: str) -> bool:
    """True if two readings differ at most in optional neutral tones."""
    without_tones = PinyinSpelling.without_tones
    pairs = list(zip(listed.lower().split(), reading.split()))
    return len(listed.split()) == len(reading.split()) and all(
        a == b or without_tones(a) == without_tones(b) and without_tones(a) in (a, b)
        for a, b in pairs
    )


def _letters(pinyin: str) -> str:
    return re.sub(r"[^a-zü]", "", PinyinSpelling.without_tones(pinyin))


def _with_everyday_use(word: str, meaning: str) -> str:
    return f"{meaning}; {_ALSO_MEANS[word]}" if word in _ALSO_MEANS else meaning
