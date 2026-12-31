"""Writes numbers in characters, so that they get pinyin too."""

from __future__ import annotations

import re

_DIGITS = "零一二三四五六七八九"
_UNITS = ("", "十", "百", "千")
_NUMBER = re.compile(r"(第)?(\d+(?:,\d{3})*)(?:\.(\d+))?(%?)([:：](?=\d))?(?=(.?))")


class NumberReader:
    """3点 becomes 三点, and 2024年 becomes 二零二四年."""

    @staticmethod
    def in_characters(text: str) -> tuple[str, list[int]]:
        """The text, and for each of its characters the place in ``text`` where it comes from."""
        written, places, end = "", [], 0
        for match in _NUMBER.finditer(text):
            spelled = _spell(match)
            written += text[end : match.start()] + spelled
            places += [*range(end, match.start()), *[match.start()] * len(spelled)]
            end = match.end()
        return written + text[end:], [*places, *range(end, len(text))]


def _spell(match: re.Match) -> str:
    ordinal, whole, decimals, percent, colon, after = match.groups()
    whole = whole.replace(",", "")
    if (after == "年" and len(whole) == 4) or len(whole) > 8 or (whole[0] == "0" and len(whole) > 1):
        spelled = _digits(whole)  # a year, a telephone number or 007
    elif whole == "2" and not (ordinal or decimals or percent) and after not in "月日号號楼樓年级級班":
        spelled = "两"
    else:
        spelled = _number(int(whole))
    if decimals:
        spelled += "点" + _digits(decimals)
    return (ordinal or "") + ("百分之" if percent else "") + spelled + ("点" if colon else "")


def _digits(number: str) -> str:
    return "".join(_DIGITS[int(digit)] for digit in number)


def _number(number: int) -> str:
    if number >= 10000:
        rest = number % 10000
        zero = "零" if 0 < rest < 1000 else ""
        return _number(number // 10000) + "万" + zero + (_number(rest) if rest else "")
    spelled, gap = "", False
    for place, digit in zip(range(len(str(number)) - 1, -1, -1), str(number)):
        if digit == "0":
            gap = bool(spelled)
            continue
        spelled += ("零" if gap else "") + _DIGITS[int(digit)] + _UNITS[place]
        gap = False
    return re.sub("^一十", "十", spelled) or "零"
