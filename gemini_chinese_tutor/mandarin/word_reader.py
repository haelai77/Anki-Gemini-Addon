"""Splits a text into words and finds how each word is read."""

from __future__ import annotations

import warnings
from functools import lru_cache

from ..vendored_packages import VendoredPackages
from .cedict import Cedict
from .pinyin_rules import PinyinRules
from .pinyin_spelling import PinyinSpelling

with VendoredPackages(), warnings.catch_warnings():
    warnings.simplefilter("ignore")
    import jieba
    import pypinyin
    from pypinyin.phrases_dict import phrases_dict as PYPINYIN_PHRASES

jieba.setLogLevel(60)

Reading = tuple[str, bool]  # one character's pinyin, and whether it is sure


class WordReader:
    """Reads one word at a time, from pypinyin's phrase data and CC-CEDICT."""

    def __init__(self, cedict: Cedict) -> None:
        self._cedict = cedict

    @staticmethod
    def split(text: str) -> list[str]:
        return list(jieba.cut(text))

    @staticmethod
    @lru_cache(maxsize=8192)
    def character_readings(char: str) -> tuple[str, ...]:
        """Every reading the character dictionary lists, most common first."""
        return tuple(pypinyin.pinyin(char, heteronym=True)[0])

    def read(self, word: str, before: str, after: str) -> list[Reading]:
        """A reading for each character. ``before`` and ``after`` are the words next door."""
        # 一 and 不 change tone in speech and the dictionaries are inconsistent about writing
        # it. Always use the dictionary tone, as textbooks do.
        fixed = {"一": "yī", "不": "bù"}
        return [
            (fixed.get(char, pinyin), sure or char in fixed)
            for char, (pinyin, sure) in zip(word, self._read_as_spoken(word, before, after))
        ]

    def _read_as_spoken(self, word: str, before: str, after: str) -> list[Reading]:
        if len(word) == 1:
            return [self._read_character(word, before, after)]
        if reading := PinyinRules.for_word(word, before, after):
            return [(pinyin, True) for pinyin in reading.split()]
        if found := self.look_up(word):
            return found
        # Unknown word: take the longest known piece from the left and carry on.
        for size in range(len(word) - 1, 0, -1):
            head, tail = word[:size], word[size:]
            if size == 1 or self.look_up(head):
                found = self.read(head, before, tail) + self.read(tail, before + head, after)
                return self._split_later(word, before, after, found) or found
        raise AssertionError("unreachable")

    def _read_character(self, char: str, before: str, after: str) -> Reading:
        return (
            PinyinRules.for_character(char, before, after)
            or PinyinRules.SINGLE.get(char)
            or (self.character_readings(char)[0], True)
        )

    def look_up(self, word: str) -> list[Reading] | None:
        """The word's reading in the tables or dictionaries, whatever is around it."""
        if word in PinyinRules.UNSURE_WORDS:
            usual, *others = (reading.split() for reading in PinyinRules.UNSURE_WORDS[word])
            return [
                (pinyin, all(pinyin == other[i] for other in others))
                for i, pinyin in enumerate(usual)
            ]
        if word in PinyinRules.SAGES:
            first, last = PinyinRules.SAGES[word].split()
            return [(first, True), (last, False)]
        chosen = PinyinRules.OVERRIDES.get(word) or PinyinRules.EVERYDAY.get(word)
        if chosen:
            return [(pinyin, True) for pinyin in chosen.split()]
        found = self._in_dictionaries(word)
        choices = self._cedict.readings_of(word)
        if found and len(choices) > 1:
            # Nothing here says which is meant, so mark each character on which they differ.
            shown = " ".join(pinyin for pinyin, _ in found)
            best = (shown if shown in choices else choices[0]).split()
            return [
                (pinyin, len({choice.split()[i] for choice in choices}) == 1)
                for i, pinyin in enumerate(best)
            ]
        return found

    def _in_dictionaries(self, word: str) -> list[Reading] | None:
        """What the two dictionaries say. Where they really disagree it is a guess."""
        first = (
            [readings[0] for readings in PYPINYIN_PHRASES[word]]
            if word in PYPINYIN_PHRASES
            else None
        )
        phrases = self._cedict.phrases
        second = phrases[word].split() if word in phrases else None
        only = self._cedict.only_reading(word)
        if only and (not second or len(second) == len(only)):
            # The phrase list holds one reading per word, sometimes the wrong one. Keep its 儿 (er).
            spoken = ["er" if pinyin == "r" else pinyin for pinyin in second or only]
            second = [
                in_phrase if char == "儿" else listed
                for char, listed, in_phrase in zip(word, only, spoken)
            ]
            if first and len(first) == len(word):
                return [
                    (b, char == "儿" or not PinyinSpelling.really_differ(a, b))
                    for char, a, b in zip(word, first, second)
                ]
            return [(pinyin, True) for pinyin in second]
        if first and second and len(first) == len(second) == len(word):
            # On an optional neutral tone follow CC-CEDICT (xǐhuan rather than xǐhuān).
            return [
                (a, False) if PinyinSpelling.really_differ(a, b) else (b, True)
                for a, b in zip(first, second)
            ]
        either = first or second
        if either and len(either) == len(word):
            return [(pinyin, True) for pinyin in self._with_light_ending(word, either)]
        return None

    def _with_light_ending(self, word: str, reading: list[str]) -> list[str]:
        """pypinyin's longer words lose light tones: 好消息 ends like 消息, xiāo xi.

        Three characters only. In four, the ending is often another word: 见笑大方 is dà fāng.
        So is the start (打手势 is not 打手 + 势), and 人家 (好人家 is a family, rén jiā).
        """
        end = word[1:]
        if len(word) != 3 or word in self._cedict.entries or end == "人家":
            return reading
        everyday = PinyinRules.EVERYDAY
        known = everyday[end].split() if end in everyday else self._cedict.only_reading(end)
        if known and _is_lighter(reading[1:], known):
            return [reading[0], *known]
        return reading

    def _split_later(
        self, word: str, before: str, after: str, found: list[Reading]
    ) -> list[Reading] | None:
        """黑头发 is 黑 + 头发, not 黑头 + 发. But 成长期 is 成长 + 期, not 成 + 长期, so the commoner
        ending is only believed if it settles a guess, adds a light tone or was chosen by hand."""
        end = word[1:]
        if (
            len(word) != 3
            or not self.look_up(end)
            or self._frequency(end) <= self._frequency(word[:2])
        ):
            return None
        other = self.read(word[0], before, end) + self.read(end, before + word[0], after)
        if other[0][0] != found[0][0] or not all(sure for _, sure in other):
            return None
        lighter = _is_lighter([pinyin for pinyin, _ in found], [pinyin for pinyin, _ in other])
        guessed = not all(sure for _, sure in found)
        by_hand = end in PinyinRules.OVERRIDES or end in PinyinRules.EVERYDAY
        return other if guessed or lighter or by_hand else None

    @staticmethod
    def _frequency(word: str) -> int:
        jieba.initialize()  # does nothing the second time
        return jieba.dt.FREQ.get(word) or 0


def _is_lighter(full: list[str], light: list[str]) -> bool:
    """True if ``light`` is ``full``, or the same with some light tones."""
    return all(a == b or PinyinSpelling.without_tones(a) == b for a, b in zip(full, light))
