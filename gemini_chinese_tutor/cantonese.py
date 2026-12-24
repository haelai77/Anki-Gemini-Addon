"""Dictionary-based jyutping for Cantonese. No AI is involved anywhere in this file.

ToJyutping's word list gives most readings. It is less good at everyday characters that stand
alone, so those have small rules here. They were checked against recorded conversations: the Hong
Kong Cantonese Corpus. Readings that are still a guess are returned with ``sure=False``.
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import replace
from functools import lru_cache

from .dictionary import short
from .pinyin_tools import HANZI, VENDOR, Syllable, entries, ruby_html

# Whole words that the word list gets wrong, reads formally or doesn't have.
WORDS = {
    "請問": "cing2 man6",
    "呢度": "ni1 dou6",
    "鋪頭": "pou3 tau2",
    "行長": "hong4 zoeng2",
    "嗰陣時": "go2 zan6 si4",
    "唔會": "m4 wui5",
    "唔會話": "m4 wui5 waa6",
    "會唔會": "wui5 m4 wui5",
    "唔會唔": "m4 wui5 m4",
    "會見到": "wui5 gin3 dou2",
    "會考慮": "wui5 haau2 leoi6",
    "間房": "gaan1 fong2",
    "女朋友": "neoi5 pang4 jau5",
    "好奇怪": "hou2 kei4 gwaai3",
    "好奇妙": "hou2 kei4 miu6",
    "幾大": "gei2 daai6",
    "咁上下": "gam3 soeng6 haa2",
    "咁大": "gam3 daai6",
    "兩粒": "loeng5 nap1",
    "唔好行": "m4 hou2 haang4",
    "昨日": "zok6 jat6",
    "昨天": "zok6 tin1",
    "昨晚": "zok6 maan5",
    "聽說": "ting1 syut3",
    "訂票": "deng6 piu3",
    "訂位": "deng6 wai2",
    "訂房": "deng6 fong2",
    "坐下": "co5 haa6",
    "請坐": "cing2 co5",
    "上來": "soeng5 lai4",
    "上嚟": "soeng5 lai4",
    "上去": "soeng5 heoi3",
    "登上": "dang1 soeng5",
    "傳奇": "cyun4 kei4",
    "政治家": "zing3 zi6 gaa1",
    "組成部分": "zou2 sing4 bou6 fan6",
    "相處": "soeng1 cyu5",
    "又名": "jau6 ming4",
    "左右": "zo2 jau6",
    "嘅話": "ge3 waa2",
    "即係話": "zik1 hai6 waa6",
    "生字": "saang1 zi6",
    **{f"{side}邊": f"{reading} bin6" for side, reading in {
        "裏": "leoi5", "裡": "leoi5", "入": "jap6", "外": "ngoi6", "前": "cin4", "後": "hau6",
        "上": "soeng6", "下": "haa6", "左": "zo2", "右": "jau6", "嗰": "go2", "呢": "ni1",
        "兩": "loeng5", "東": "dung1", "南": "naam4", "西": "sai1", "北": "bak1",
    }.items()},
    **{f"{start}量": f"{reading} loeng6" for start, reading in {
        "水": "seoi2", "總": "zung2", "儲": "cyu5", "批": "pai1", "降水": "gong3 seoi2",
    }.items()},
}

# In the word list, but wrong here: 係咁 is hai6 gam2 only at the end, as in 就係咁.
SKIP = {"係咁"}

# Rules for one character. The last one that fits wins: (before, after, reading). ``None`` fits
# anything, "" the start or end of a clause, "*" any character, otherwise a set of characters.
Rules = dict[str, list[tuple[str | None, str | None, str]]]

# These hold in every word that the word list doesn't have, such as 睇到.
ALWAYS: Rules = {
    "返": [(None, None, "faan1")],
    "番": [(None, None, "faan1")],
    "嗎": [(None, None, "maa3")],
    "坐": [(None, None, "co5")],
    "噉": [(None, None, "gam2")],
    "吃": [(None, None, "hek3")],
    "吓": [("*", None, "haa5"), ("", "", "haa2")],
    "下": [("睇講諗試等問傾玩行坐食飲聽學做寫用搵揾幫打估休息", None, "haa5")],
    "房": [("間", None, "fong2")],
    "長": [("校部市省縣區處隊團廠院班家會局鄉鎮營組庭軍董社站船館科所員", None, "zoeng2")],
    "到": [("睇見聽搵揾買做得諗估學攞收用影借遇撞感覺幫唔", None, "dou2")],
}

# These hold only when the character isn't part of a word.
VERY = "好幾咁太最更真"
SOMEONE = "我你佢"
ALONE: Rules = {
    "咪": [(None, None, "mai6")],
    "下": [
        (None, None, "haa6"),
        ("*", None, "haa5"),
        ("樓之屬底", None, "haa6"),
        (None, "個次星禮晝邊半面", "haa6"),
    ],
    "呢": [
        (None, None, "ne1"),
        (None, "個啲度樣次位間本件隻條張部架班份排邊種點一兩三幾頭處杯支枝首套句篇座場嗰", "ni1"),
        ("", None, "ni1"),
    ],
    "間": [(None, None, "gaan1")],
    "房": [(None, None, "fong2")],
    "女": [(None, None, "neoi5"), ("個仔阿隻嘅" + SOMEONE, None, "neoi2"), (None, "同", "neoi5")],
    "請": [(None, None, "ceng2"), ("", None, "cing2"), (None, "咗佢", "ceng2")],
    "重": [(None, None, "zung6"), (VERY, None, "cung5"), (None, "箱嘢", "cung5")],
    "成": [(None, None, "sing4"), (None, "個間班條年月晚朝百千萬十幾本架張隻", "seng4")],
    "魚": [(None, None, "jyu2")],
    "咁": [(None, None, "gam3"), (None, "", "gam2"), (None, "樣上就", "gam2")],
    "樣": [(None, None, "joeng6"), ("個", None, "joeng2")],
    "話": [(None, None, "waa6"), ("句啲嘅講聽", "", "waa2")],
    "會": [(None, None, "wui5"), ("開個次場", None, "wui2")],
    "上": [(None, None, "soeng6"), (None, "車堂班網山樓床枱機船嚟來去到咗", "soeng5")],
    "碟": [(None, None, "dip2")],
    "儲": [(None, None, "cou5")],
    "着": [(None, None, "zoek3")],
    "著": [(None, None, "zoek3")],
    "正": [(None, None, "zing3"), (VERY, None, "zeng3")],
    "爭": [(None, None, "zaang1")],
    "位": [(None, None, "wai6"), ("有冇個搵揾讓霸訂座", None, "wai2")],
    "訂": [(None, None, "deng6")],
    "雀": [(None, None, "zoek2")],
    "聲": [(None, None, "seng1")],
    "使": [(None, None, "sai2")],
    "相": [(None, None, "soeng2")],
    "排": [(None, None, "paai4")],
    "近": [(None, None, "kan5")],
    "假": [(None, None, "gaa2"), ("放日拜個啲", None, "gaa3")],
    "處": [(None, None, "cyu3")],
    "試": [(None, None, "si3"), ("個啲考", None, "si5")],
    "袋": [(None, None, "doi2")],
    "偈": [(None, None, "gai2")],
    "長": [
        (None, None, "coeng4"),
        (None, "大高得", "zoeng2"),
    ],
    "量": [(None, None, "loeng6"), (None, "下吓咗度", "loeng4")],
    "片": [(None, None, "pin3"), ("睇條影啲套", None, "pin2")],
    "背": [(None, None, "bui6"), ("個隻", None, "bui3"), (None, "住起囊包脊", "bui3")],
    "率": [(None, None, "leot2")],
}
# Everyday characters whose reading depends on the meaning, so even a rule is a guess.
GUESSES = set("背咪當數彈")

_SOUND = r"(?:(?:[gk]w?|ng|[bpmfdtnlhwzcsj])?(?:aa?|oe?|eo?|yu|u|i)(?:ng|[iumnptk])?|m|ng)[1-6]"
JYUTPING = re.compile(rf"\s*[(（]\s*{_SOUND}(?:\s*{_SOUND})*\s*[)）]|\s*\b{_SOUND}(?:\s+{_SOUND})*\b")


@lru_cache(maxsize=1)
def _data() -> dict:
    return json.loads((VENDOR / "cantonese.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _tree():
    """The word list as nested dictionaries, one character deep each."""
    sys.path.insert(0, str(VENDOR))  # our own copy, without affecting other add-ons
    try:
        from ToJyutping.Trie import root
    finally:
        sys.path.remove(str(VENDOR))
    return root


def load() -> None:
    """This takes a second or two, so do it before it is needed."""
    _data()
    _tree()


def _longest(text: str, start: int) -> tuple[int, list[str]]:
    """The longest word at ``start``: its length and readings. No readings if it is unknown."""
    size, readings = 1, []
    for length in range(min(8, len(text) - start), 1, -1):
        if own := WORDS.get(text[start : start + length]):
            size, readings = length, own.split()
            break
    node = _tree()
    for i in range(start, len(text)):
        node = node.get(text[i])
        if node is None:
            break
        if text[start : i + 1] in SKIP:
            continue
        if node.v and (i - start + 1 > size or not readings):
            size = i - start + 1
            first = node.v[0]
            readings = [first.jyutping] if size == 1 else [s.jyutping for s in first]
    return size, readings


def _in_word(text: str, at: int) -> bool:
    """Whether the character is part of a longer dictionary word.

    The word list leaves out words that are read the usual way, such as 相信.
    """
    for size in (4, 3, 2):
        for start in range(max(0, at - size + 1), min(at, len(text) - size) + 1):
            if _is_word(text[start : start + size]):
                return True
    return False


def _is_word(text: str) -> bool:
    return text in _data()["words"] or simplified(text) in entries()


def _fits(rule: str | None, char: str) -> bool:
    if rule is None:
        return True
    if rule in ("", "*"):
        return bool(char) == bool(rule)
    return bool(char) and char in rule


def annotate(text: str) -> list[Syllable]:
    """Each character with its jyutping, like ``pinyin_tools.annotate``."""
    out: list[Syllable] = []
    i = 0
    while i < len(text):
        if not HANZI.match(text[i]):
            out.append(Syllable(text[i]))
            i += 1
            continue
        size, readings = _longest(text, i)
        sure = bool(readings)
        if size == 1:
            before = text[i - 1] if i and HANZI.match(text[i - 1]) else ""
            after = text[i + 1] if i + 1 < len(text) and HANZI.match(text[i + 1]) else ""
            alone = not _in_word(text, i)
            rules = [*(ALONE.get(text[i], []) if alone else []), *ALWAYS.get(text[i], [])]
            for left, right, reading in rules:
                if _fits(left, before) and _fits(right, after):
                    readings, sure = [reading], True
            sure = sure and not (alone and text[i] in GUESSES)
        word = text[i : i + size]
        for char, reading in zip(word, readings or [""]):
            out.append(Syllable(char, reading or "?", sure, word))
        i += size
    return out


# --- characters -------------------------------------------------------------------

# In simplified text these stand for a Cantonese word more often than for themselves.
_LOOSE = {"系": "係", "里": "裏", "后": "後"}


def clean(text: str) -> str:
    """Gemini's Cantonese in traditional characters, without any jyutping of its own."""
    text = JYUTPING.sub("", text).strip()
    data = _data()
    if not set(text) & set(data["only_simplified"]):
        return text
    table, out, i = data["traditional"], [], 0
    while i < len(text):
        for size in range(min(6, len(text) - i), 0, -1):
            part = text[i : i + size]
            if size > 1 and part in table:
                out.append(table[part])
                break
        else:
            size, char = 1, text[i]
            out.append(table[char] if char in data["only_simplified"] else _LOOSE.get(char, char))
        i += size
    return "".join(out)


def simplified(text: str) -> str:
    table = _data()["simplified"]
    return "".join(table.get(char, char) for char in text)


def show(text: str, simple: bool) -> str:
    """``text`` in the characters you chose."""
    return simplified(text) if simple else text


def html(text: str, simple: bool) -> str:
    """HTML with jyutping above each character. ``text`` is in traditional characters."""

    def read(text: str) -> list[Syllable]:
        return [replace(s, char=show(s.char, simple)) for s in annotate(text)]

    return ruby_html(text, read=read)


# --- looking up a word ------------------------------------------------------------


def _word_at(text: str, index: int) -> tuple[int, int]:
    """Where the word covering ``index`` starts and ends, taking the longest words first."""
    start = 0
    while True:
        for size in range(min(6, len(text) - start), 0, -1):
            if size == 1 or _is_word(text[start : start + size]):
                break
        if start + size > index:
            return start, start + size
        start += size


def look_up(text: str, index: int, simple: bool) -> dict | None:
    """Describe the word covering ``text[index]``, as ``dictionary.look_up`` does."""
    if not 0 <= index < len(text) or not HANZI.match(text[index]):
        return None
    start, end = _word_at(text, index)
    word, here = text[start:end], annotate(text)[start:end]
    reading = " ".join(s.pinyin for s in here)
    found = sorted(_data()["words"].get(word, []), key=lambda e: e[0] != reading)
    if not found or found[0][0] != reading:  # Mandarin words are only in the other dictionary
        found = [["", e[1]] for e in entries().get(simplified(word), [])[:1]] + found
    return {
        "word": show(word, simple),
        "start": start,
        "length": end - start,
        "pinyin": reading,
        "sure": all(s.sure for s in here),
        "meaning": short(found[0][1]) if found else "",
        "others": [
            {"pinyin": e[0], "meaning": short(e[1], 60)} for e in found[1:] if e[0] != reading
        ][:2],
    }
