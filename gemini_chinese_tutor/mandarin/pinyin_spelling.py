"""How pinyin is written: with tone marks, with tone numbers or with neither."""

from __future__ import annotations

import re
import unicodedata

_TONE_MARKS = "\u0300\u0301\u0304\u030c"
_SYLLABLES = re.compile(
    r"(?:(?![bpfw]e(?![in]))(?:zh|ch|sh|[bpmfdtnlgkhjqxrzcsyw])?"
    r"(?:iang|iong|uang|ueng|ang|eng|ing|ong|ian|iao|uai|uan|van|üan|"
    r"ai|ei|ao|ou|an|en|er|ia|ie|iu|in|ua|uo|ui|un|üe|ue|ün|a|o|e|i|u|ü)r?)+"
)
_NUMBERED = re.compile(r"([a-zü]+)([1-5])")
_MARK_FOR_NUMBER = {"1": "\u0304", "2": "\u0301", "3": "\u030c", "4": "\u0300", "5": ""}


class PinyinSpelling:
    """Questions about written pinyin. It knows the spelling only, not the words."""

    @staticmethod
    def without_tones(pinyin: str) -> str:
        """Drop tone marks but keep ü."""
        decomposed = unicodedata.normalize("NFD", pinyin.lower())
        return unicodedata.normalize("NFC", re.sub(f"[{_TONE_MARKS}]", "", decomposed))

    @staticmethod
    def really_differ(first: str, second: str) -> bool:
        """True unless the two only disagree about an optional neutral tone."""
        if first == second:
            return False
        plain_first = PinyinSpelling.without_tones(first)
        plain_second = PinyinSpelling.without_tones(second)
        return plain_first != plain_second or (plain_first != first and plain_second != second)

    @staticmethod
    def is_pinyin(word: str) -> bool:
        """True if ``word`` could be pinyin, with or without tone marks."""
        return bool(_SYLLABLES.fullmatch(re.sub("['’]", "", PinyinSpelling.without_tones(word))))

    @staticmethod
    def is_toned_pinyin(word: str) -> bool:
        as_written = unicodedata.normalize("NFC", word.lower())
        has_tone = PinyinSpelling.without_tones(word) != as_written
        return has_tone and PinyinSpelling.is_pinyin(word)

    @staticmethod
    def joined(pinyin: str) -> str:
        """luo4, Luò and luò become the same."""
        text = re.sub(r"[\s'’·-]", "", pinyin).lower().replace("u:", "ü").replace("v", "ü")
        return _NUMBERED.sub(lambda match: _marked(match[1], match[2]), text)

    @staticmethod
    def numbered(syllable: str) -> str:
        """hǎo becomes hao3. A light tone is 5."""
        syllable = syllable.lower()
        found = re.search(f"[{_TONE_MARKS}]", unicodedata.normalize("NFD", syllable))
        numbers = {mark: number for number, mark in _MARK_FOR_NUMBER.items()}
        return PinyinSpelling.without_tones(syllable) + (numbers[found[0]] if found else "5")

    @staticmethod
    def is_same_reading(written: str, reading: str) -> bool:
        """True if they differ at most in light tones. ``written`` has been ``joined``."""
        without_tones = PinyinSpelling.without_tones
        if without_tones(written) != without_tones(PinyinSpelling.joined(reading)):
            return False
        at = 0
        for syllable in reading.lower().split():
            part = written[at : at + len(syllable)]
            at += len(syllable)
            if part != syllable and without_tones(syllable) not in (part, syllable):
                return False
        return written != without_tones(written) or reading == without_tones(reading)


def _marked(letters: str, tone: str) -> str:
    """Put the tone mark where pinyin has it: a or e, the o of ou, otherwise the last vowel."""
    at = next((letters.index(vowel) for vowel in ("a", "e", "ou") if vowel in letters), -1)
    if at < 0:
        at = max((i for i, letter in enumerate(letters) if letter in "iouü"), default=-1)
    if at < 0:
        return letters
    marked = letters[: at + 1] + _MARK_FOR_NUMBER[tone] + letters[at + 1 :]
    return unicodedata.normalize("NFC", marked)
