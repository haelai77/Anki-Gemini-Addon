"""Offline word lookup for the hover popup (CC-CEDICT, no AI)."""

from __future__ import annotations

import json
import re
from functools import lru_cache

from .pinyin_tools import HANZI, VENDOR, Syllable, annotate, bare

MAX_MEANING = 170


@lru_cache(maxsize=1)
def entries() -> dict[str, list[list[str]]]:
    return json.loads((VENDOR / "cedict.json").read_text(encoding="utf-8"))


def word_spans(text: str) -> list[tuple[int, int]]:
    """(start, end) of each Chinese word."""
    spans = []
    syllables = annotate(text)
    i = 0
    while i < len(syllables):
        if syllables[i].pinyin:
            size = len(syllables[i].word)
            spans.append((i, i + size))
            i += size
        else:
            i += 1
    return spans


def look_up(text: str, index: int) -> dict | None:
    """Describe the word covering ``text[index]``, using the sentence for its reading."""
    if not 0 <= index < len(text) or not HANZI.match(text[index]):
        return None
    syllables = annotate(text)
    if len(syllables) != len(text):
        return None
    start, end = next((s, e) for s, e in word_spans(text) if s <= index < e)
    start, end = _known_part(text, start, end, index)
    return _describe(syllables, start, end)


def look_up_word(sentence: str, word: str) -> dict:
    """The same for ``word`` as it is read in ``sentence``, even inside a longer word."""
    start = sentence.index(word)
    return _describe(annotate(sentence), start, start + len(word))


def _describe(syllables: list[Syllable], start: int, end: int) -> dict:
    here = syllables[start:end]
    word = "".join(s.char for s in here)
    reading = " ".join(s.pinyin for s in here)

    found = entries().get(word, [])
    plain = _plain(reading)
    # Same tones first, then same letters (dictionaries differ on neutral tones).
    ranked = sorted(found, key=lambda e: (e[0].lower() != reading, _plain(e[0]) != plain))
    matched = [e for e in ranked if _plain(e[0]) == plain]
    best = matched[0] if matched else (ranked[0] if ranked else None)
    others = [e for e in ranked if e is not best and not e[0][:1].isupper()]
    return {
        "word": word,
        "start": start,
        "length": end - start,
        "pinyin": reading,
        "sure": all(s.sure for s in here),
        "meaning": _short(best[1]) if best else "",
        "others": [{"pinyin": p, "meaning": _short(m, 60)} for p, m in others[:3]],
    }


def _known_part(text: str, start: int, end: int, index: int) -> tuple[int, int]:
    """The longest dictionary word inside text[start:end] that covers index."""
    for size in range(end - start, 1, -1):
        for s in range(max(start, index - size + 1), min(index, end - size) + 1):
            if text[s : s + size] in entries():
                return s, s + size
    return index, index + 1


def _plain(pinyin: str) -> str:
    return re.sub(r"[^a-zü]", "", bare(pinyin))


def _short(meaning: str, limit: int = MAX_MEANING) -> str:
    if len(meaning) <= limit:
        return meaning
    return meaning[:limit].rsplit(";", 1)[0].rstrip() + "; …"
