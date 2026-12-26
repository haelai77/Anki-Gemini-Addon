"""The tones as they are said. Pinyin is written nǐ hǎo and bù shì, but people say ní hǎo, bú shì."""

from __future__ import annotations

from collections.abc import Sequence

from ..mandarin.pinyin_spelling import PinyinSpelling
from ..mandarin.syllable import Syllable

_NUMERALS = "零〇一二三四五六七八九"
_COUNTED_IN_ORDER = "月号日楼级班"  # 一月 is the first month, not one month


class ToneChanges:
    """Works on the syllables of a text, and leaves what the panel shows alone."""

    @staticmethod
    def spoken(syllables: Sequence[Syllable]) -> list[str]:
        """Each syllable with the number of its tone (5 is light), or "" for anything else."""
        written = [
            PinyinSpelling.numbered(syllable.pinyin) if syllable.pinyin else ""
            for syllable in syllables
        ]
        chars = [syllable.char for syllable in syllables]
        words = _word_numbers(syllables)
        spoken = list(written)
        for i, char in enumerate(chars):
            if written[i] == "yi1" and char == "一":
                spoken[i] = "yi" + _tone_of_one(i, chars, written, words)
            elif written[i] == "bu4" and char == "不":
                if _between_twins(i, chars):
                    spoken[i] = "bu5"
                elif _tone(i + 1, chars, written) == "4":
                    spoken[i] = "bu2"
        _change_third_tones(spoken, words)
        return spoken


def _word_numbers(syllables: Sequence[Syllable]) -> list[int]:
    """The same number for all the characters of a word."""
    numbers, left, number = [], 0, 0
    for syllable in syllables:
        if not left:
            left, number = max(len(syllable.word), 1), number + 1
        numbers.append(number)
        left -= 1
    return numbers


def _tone(place: int, chars: list[str], written: list[str]) -> str:
    if place >= len(chars) or not written[place]:
        return ""
    return "4" if chars[place] == "个" else written[place][-1]  # 一个 is yí gè, however light


def _between_twins(place: int, chars: list[str]) -> bool:
    """看一看 and 好不好."""
    return 0 < place < len(chars) - 1 and chars[place - 1] == chars[place + 1]


def _tone_of_one(place: int, chars: list[str], written: list[str], words: list[int]) -> str:
    before = chars[place - 1] if place else ""
    after = chars[place + 1] if place + 1 < len(chars) else ""
    next_tone = _tone(place + 1, chars, written)
    ends_word = before and words[place - 1] == words[place] and words[place + 1 :][:1] != [words[place]]
    if _between_twins(place, chars):
        return "5"
    if not next_tone or ends_word or (before and before in f"第十{_NUMERALS}"):
        return "1"  # 唯一, 第一次, 十一点
    if after in _NUMERALS + _COUNTED_IN_ORDER or "".join(chars[place + 1 : place + 3]) == "年级":
        return "1"
    return "2" if next_tone == "4" else "4"


def _change_third_tones(spoken: list[str], words: list[int]) -> None:
    """Before another third tone, a third tone is said like a second one."""
    start = 0
    while start < len(spoken):
        end = start
        while end < len(spoken) and spoken[end].endswith("3"):
            end += 1
        if end - start > 1:
            for place in _raised(start, end, words):
                spoken[place] = spoken[place][:-1] + "2"
        start = max(end, start + 1)


def _raised(start: int, end: int, words: list[int]) -> set[int]:
    """Which places of a run of third tones change.

    People say such a run in pairs. Words stay whole, and single characters pair up from the
    right: 我 很好, 我 想买 两把 雨伞.
    """
    raised, place, single = set(), end - 1, False
    while place >= start:
        in_word = place > start and words[place - 1] == words[place]
        if in_word:
            raised.add(place - 1)
            single = False
        elif place + 1 < end and words[place] == words[place + 1]:
            single = False  # the first character of a word
        elif single:
            raised.add(place)
            single = False
        else:
            single = True
        place -= 1
    for place in range(end - 2, start - 1, -1):
        if place not in raised and place + 1 not in raised:
            raised.add(place)  # two would be left side by side
    return raised
