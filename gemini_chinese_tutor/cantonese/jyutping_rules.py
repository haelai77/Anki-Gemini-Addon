"""Cantonese readings that the word list gets wrong or leaves open.

The rules were checked against recorded conversations: the Hong Kong Cantonese Corpus.
"""

from __future__ import annotations

# Rules for one character. The last one that fits wins: (before, after, reading). ``None`` fits
# anything, "" the start or end of a clause, "*" any character, otherwise a set of characters.
Rules = dict[str, list[tuple[str | None, str | None, str]]]


class JyutpingRules:
    """Tables written by hand, and how to use them."""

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

    @classmethod
    def for_character(cls, char: str, before: str, after: str, alone: bool) -> str | None:
        """The reading that the rules give, or None. ``alone``: it isn't part of a word."""
        rules = [*(cls.ALONE.get(char, []) if alone else []), *cls.ALWAYS.get(char, [])]
        fitting = [
            reading
            for left, right, reading in rules
            if cls._fits(left, before) and cls._fits(right, after)
        ]
        return fitting[-1] if fitting else None

    @staticmethod
    def _fits(rule: str | None, char: str) -> bool:
        if rule is None:
            return True
        if rule in ("", "*"):
            return bool(char) == bool(rule)
        return bool(char) and char in rule
