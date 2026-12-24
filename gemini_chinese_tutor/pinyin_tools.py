"""Dictionary-based pinyin. No AI is involved anywhere in this file.

Two dictionaries (pypinyin's phrase data and CC-CEDICT) are looked up word by word,
after jieba has split the sentence. Characters that have several readings and stand
alone are settled by small grammar rules. Whatever is still a guess is returned with
``sure=False`` so the UI can say so.
"""

from __future__ import annotations

import html
import json
import re
import sys
import unicodedata
import warnings
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path

VENDOR = Path(__file__).parent / "vendor"

# Import our bundled copies, then restore sys.path so other add-ons are unaffected.
sys.path.insert(0, str(VENDOR))
try:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        import jieba
        import pypinyin
        from pypinyin.phrases_dict import phrases_dict as _BASE
finally:
    sys.path.remove(str(VENDOR))

jieba.setLogLevel(60)

HANZI = re.compile(r"[\u3400-\u9fff]")
# One Chinese character, or a whole English phrase: "I don't know". No other punctuation.
PIECE = re.compile(r"[\u3400-\u9fff]|[^\W_\u3400-\u9fff]+(?:[ '’-][^\W_\u3400-\u9fff]+)*")
_TONES = "\u0300\u0301\u0304\u030c"


@dataclass(frozen=True)
class Syllable:
    char: str
    pinyin: str = ""  # empty for punctuation, Latin letters, digits
    sure: bool = True
    word: str = ""


@lru_cache(maxsize=1)
def _cedict() -> dict[str, str]:
    return json.loads((VENDOR / "cedict_phrases.json").read_text(encoding="utf-8"))


# Words where both dictionaries are wrong or unhelpful for modern standard Mandarin.
OVERRIDES = {
    "一场": "yī chǎng",
    "看似": "kàn sì",
    "划痕": "huá hén",
    "褪色": "tuì sè",
    "觉得": "jué de",
    "视为": "shì wéi",
    "温差": "wēn chā",
    "兼职": "jiān zhí",
    "颈椎": "jǐng zhuī",
    "照片": "zhào piàn",
    "教学": "jiào xué",
    "更深": "gèng shēn",
    "直发抖": "zhí fā dǒu",
    "当天": "dàng tiān",
    "大夫": "dài fu",
    "下载": "xià zài",
    "不得了": "bù dé liǎo",
    "肚子": "dù zi",
    "好处": "hǎo chù",
    "时差": "shí chā",
    "倒车": "dào chē",
    "转动": "zhuàn dòng",
    "运转": "yùn zhuǎn",
    "散发": "sàn fā",
    "落下": "luò xià",
    "还款": "huán kuǎn",
    "献血": "xiàn xuè",
    "清创": "qīng chuāng",
    "刚刚": "gāng gāng",
    "记住": "jì zhù",
    # jieba splits or joins these badly
    "重五": "zhòng wǔ",
    "做作业": "zuò zuò yè",
    "占地面积": "zhàn dì miàn jī",
    "老师傅": "lǎo shī fu",
    "到时候": "dào shí hou",
    "个别人": "gè bié rén",
    "木棉花": "mù mián huā",
    "儿媳妇": "ér xí fu",
    "孙媳妇": "sūn xí fu",
    "侄媳妇": "zhí xí fu",
    # written with the full tone in most textbooks
    "一个": "yī gè",
    "每个": "měi gè",
}

# Also a philosopher (Lǎozǐ, Zhuāngzǐ), and just as likely to be him: always a guess.
SAGES = {"老子": "lǎo zǐ", "庄子": "zhuāng zǐ"}

# Words with more than one reading in CC-CEDICT: the everyday one. 东西 is nearly always "thing"
# (dōng xi), not "east and west" (dōng xī). Others with several readings are marked as guesses.
EVERYDAY = {
    "不是": "bù shì", "东西": "dōng xi", "告诉": "gào su", "多少": "duō shao", "故事": "gù shi",
    "妻子": "qī zi", "生意": "shēng yi", "地方": "dì fang", "起来": "qǐ lai", "出来": "chū lái",
    "当时": "dāng shí", "过去": "guò qù", "过来": "guò lái", "土地": "tǔ dì", "女人": "nǚ rén",
    "人家": "rén jia", "教授": "jiào shòu", "高中": "gāo zhōng", "说法": "shuō fa", "小子": "xiǎo zi",
    "好吃": "hǎo chī", "尽量": "jǐn liàng", "尽快": "jǐn kuài", "尽可能": "jǐn kě néng",
    "大都": "dà dōu", "罢了": "bà le", "本事": "běn shi", "得罪": "dé zui", "老公": "lǎo gōng",
    "大爷": "dà ye", "工夫": "gōng fu", "大王": "dà wáng", "琢磨": "zuó mo", "播种": "bō zhǒng",
    "恶心": "ě xīn", "冷战": "lěng zhàn", "大方": "dà fang", "口音": "kǒu yīn", "个头": "gè tóu",
    "结实": "jiē shi", "澄清": "chéng qīng", "把手": "bǎ shou", "下场": "xià chǎng",
    "烟火": "yān huǒ", "出息": "chū xi", "裁缝": "cái feng", "摆设": "bǎi she", "疏散": "shū sàn",
    "好玩": "hǎo wán", "笼子": "lóng zi", "款式": "kuǎn shì", "单子": "dān zi", "卷子": "juàn zi",
    "用钱": "yòng qián", "饮水": "yǐn shuǐ", "省事": "shěng shì", "盛装": "shèng zhuāng",
    "做生意": "zuò shēng yi", "媳妇": "xí fu", "温和": "wēn hé", "利害": "lì hài", "片子": "piān zi",
    "杆子": "gān zi", "开通": "kāi tōng", "小儿": "xiǎo ér", "好事": "hǎo shì", "厉害": "lì hai",
    "倒数": "dào shǔ", "空心": "kōng xīn", "便宜": "pián yi", "结果": "jié guǒ", "重点": "zhòng diǎn",
    "地下": "dì xià", "言语": "yán yǔ", "转头": "zhuǎn tóu", "粒子": "lì zǐ", "较差": "jiào chà",
    "看好": "kàn hǎo", "乖乖": "guāi guāi", "下水": "xià shuǐ", "下调": "xià tiáo", "空地": "kòng dì",
    "差事": "chāi shi", "禁用": "jìn yòng", "失调": "shī tiáo", "转向": "zhuǎn xiàng",
    "不了": "bù liǎo", "买卖": "mǎi mai", "说道": "shuō dào", "分量": "fèn liàng", "散落": "sàn luò",
    "所长": "suǒ zhǎng", "本色": "běn sè", "供养": "gōng yǎng", "电线杆": "diàn xiàn gān",
    "虾子": "xiā zi", "穿着": "chuān zhe", "到了": "dào le",
    "中的": "zhōng de",
}

# Default reading when one of these stands alone. The bool says whether we trust it.
SINGLE: dict[str, tuple[str, bool]] = {
    "了": ("le", True), "着": ("zhe", True), "的": ("de", True), "得": ("de", True),
    "都": ("dōu", True), "和": ("hé", True), "还": ("hái", True), "更": ("gèng", True),
    "好": ("hǎo", True), "发": ("fā", True), "看": ("kàn", True), "中": ("zhōng", True),
    "重": ("zhòng", True), "难": ("nán", True), "要": ("yào", True), "与": ("yǔ", True),
    "给": ("gěi", True), "片": ("piàn", True), "脏": ("zāng", True), "场": ("chǎng", True),
    "似": ("sì", True), "少": ("shǎo", True), "觉": ("jué", False), "教": ("jiāo", True),
    "切": ("qiē", True), "薄": ("báo", True), "铺": ("pū", True), "晃": ("huàng", True),
    "差": ("chà", True), "曲": ("qǔ", True), "个": ("gè", True), "这": ("zhè", True),
    "那": ("nà", True), "谁": ("shéi", True), "只": ("zhǐ", True), "地": ("dì", False),
    "长": ("cháng", False), "为": ("wèi", False), "干": ("gàn", False),
    "种": ("zhòng", False), "转": ("zhuǎn", False), "划": ("huá", False),
    "倒": ("dào", False), "背": ("bèi", False), "结": ("jié", False),
    "卷": ("juǎn", False), "盛": ("chéng", False), "冲": ("chōng", False),
    "当": ("dāng", False), "尽": ("jìn", False), "行": ("xíng", False),
    "数": ("shǔ", False), "调": ("tiáo", False), "空": ("kōng", False),
    "假": ("jiǎ", False), "处": ("chù", True), "量": ("liàng", True),
    "分": ("fēn", False), "降": ("jiàng", False), "藏": ("cáng", False),
    "弹": ("tán", False), "传": ("chuán", False), "担": ("dān", False),
    "露": ("lù", False), "挑": ("tiāo", False), "应": ("yīng", False),
    "相": ("xiāng", False), "朝": ("cháo", False), "散": ("sàn", False),
    "落": ("luò", False), "扎": ("zhā", False), "吐": ("tǔ", False),
    "炸": ("zhà", False), "钉": ("dīng", False), "称": ("chēng", False),
    "间": ("jiān", False), "号": ("hào", False), "乐": ("lè", False),
    "正": ("zhèng", False), "载": ("zài", False), "闷": ("mēn", False),
    "圈": ("quān", False), "占": ("zhàn", False), "撒": ("sā", False),
    "奔": ("bēn", False), "磨": ("mó", False), "涨": ("zhǎng", False),
    "便": ("biàn", False), "率": ("lǜ", True), "会": ("huì", True),
    "兴": ("xìng", False), "令": ("lìng", True), "哪": ("nǎ", True),
    "吧": ("ba", True), "吗": ("ma", True), "呢": ("ne", True), "啊": ("a", True),
    "没": ("méi", True), "嗯": ("ǹg", True), "过": ("guò", True), "们": ("men", True), "把": ("bǎ", True),
    "被": ("bèi", True), "吓": ("xià", True), "喝": ("hē", True), "几": ("jǐ", True),
}

# Readings that depend on more than the words next door. The group is the character; the first
# rule that matches wins. Used only where the character is not part of a dictionary word.
_CLAUSE = "[^，。！？；,.!?;]"
_CONTEXT = [
    (re.compile(pattern), reading, sure)
    for pattern, reading, sure in (
        (rf"睡{_CLAUSE}{{0,6}}(觉)", "jiào", True),  # 睡个好觉
        (r"(重)(?=新|复|说|写|做|来|考|读|算|拍|装|播|启|抄|建|排|修|选|唱|印|查)", "chóng", True),
        (r"(中)(?=[了过]?(?:[头特大一二三四五六]等?)?(?:奖|彩票|毒|枪|弹|计|暑))", "zhòng", True),
        (r"(中)(?=[了过])", "zhòng", False),
        (r"(?:衣服|裤子|裙子|袜子|鞋|毛巾|头发|被子|床单|地|地板|路|嘴|嘴唇|杯子|碗|油漆|墨水|眼泪|汗|河|井)"
         r"(?:也|都|已经|快|就|全|终于|还没|没|没有|不){0,2}(干)(?=[了吗吧，。！？；]|$)", "gān", True),
        (r"(干)(?=了(?:[吗吧啊，。！？；]|$))", "gàn", False),  # 不干了, but 都干了 is gān
        (rf"(?:请|放|休|度){_CLAUSE}{{0,5}}(假)(?!的|如|装|话)", "jià", True),  # 请了三天假
        (r"(?<!不)(?:有|没有|抽)(空)(?=[吗吧呢，。！？；]|$)", "kòng", True),
        (r"(?<=[\u3400-\u9fff])(还)(?=[吗呢吧]?(?:[，。！？；]|$))", "huán", True),  # 什么时候还？
        (r"(处)(?=得|理|了)", "chǔ", True),
        # 系领带, 系好安全带, 把鞋带系上, but 中文系上课 is xì
        (r"(系)(?=[上好紧着]?了?[一二两三]?[个条根]?(?:红|新|黑|蓝|白)?(?:领带|领结|鞋带|安全带|围巾|腰带|皮带|带子|扣子|围裙|蝴蝶结|绳子))", "jì", True),
        (r"(?:领带|领结|鞋带|安全带|围巾|腰带|皮带|带子|扣子|围裙|绳子)(?:也|都|没|没有|要|请|快|先|已经)?(系)", "jì", True),
        (r"(?<=[\u3400-\u9fff]得)(?<![觉获取赢懂记值]得)(了)(?=吗|[，。！？；]|$)", "liǎo", True),  # 来得了吗
        (r"[一二两三四五六七八九十几这那每](行)(?=字|诗|代码|树|人|，|。|$)", "háng", True),
        (r"(看)(?=孩子|小孩|门|家)", "kàn", False),  # 看孩子 is kān when it means looking after
        (r"(倒)(?=[了一点些杯满]{0,3}(?:水|茶|酒|牛奶|咖啡|果汁|垃圾))", "dào", True),
    )
]

_COUNT = re.compile(r"[\d一二两三四五六七八九十百千万几这那哪每半某各多单]$")
_DEGREE = re.compile(r"(很|太|最|更|较|够|不|真|好|多|么|样|有|挺|米|里|尺|越|得|特别|非常|十分)$")
_DI_BEFORE = re.compile(r"[这那此各本当外内土陆两某满遍该每]$")
_DRY = re.compile(r"(没|没有|还没|很|不|完全|未|擦|晾|晒|吹|烘|太|快|哭|弄)$")


def _rule(char: str, before: str, after: str) -> tuple[str, bool] | None:
    """Grammar rules for a multi-reading character standing on its own."""
    if char == "地":
        # adverb + 地 + verb: 慢慢地走
        if len(before) >= 2 and HANZI.match(after or " ") and not _DI_BEFORE.search(before):
            return "de", True
    elif char in "只种场":
        if _COUNT.search(before):
            return {"只": "zhī", "种": "zhǒng", "场": "chǎng"}[char], True
        if char == "种" and after[:1] in ("满", "了", "着", "在", "下"):
            return "zhòng", True
    elif char == "重":
        if HANZI.match(after or " ") and after[0] not in "的了吗吧啊呢一二两三四五六七八九十百千几" and not _DEGREE.search(before):
            return "zhòng", False
    elif char == "量":
        if after[:1] in ("一", "了", "体", "身", "血"):
            return "liáng", True
    elif char == "弹":
        if after[:1] in ("得", "钢", "吉", "琴"):
            return "tán", True
    elif char == "长":
        if before.endswith("队") and before != "排队":  # 消防队长
            return "zhǎng", True
        if after[:1] in ("大", "出", "着", "成", "满", "高", "胖"):
            return "zhǎng", True
        if _DEGREE.search(before) or after[:1] in ("的", "达"):
            return "cháng", True
        if after[:1] == "了":  # 头发长了: "grew" is likelier than "is long now"
            return "zhǎng", False
    elif char == "得":
        if after[:2] == "了不":  # 高兴得了不得
            return "de", True
        if after[:1] in ("了", "过", "奖", "第"):
            return "dé", True
        if re.search(r"(你|我|他|她|们|也|都|还|就|可|总|必|又|非|只)$", before):
            return "děi", False
    elif char == "着":
        if before == "得" or before.endswith("不"):  # 睡不着
            return "zháo", True
    elif char == "了":
        if before.endswith("不"):  # 受不了
            return "liǎo", True
    elif char == "干":
        if _DRY.search(before):
            return "gān", True
        if after[:1] in ("了", "什", "活", "得", "完"):
            return "gàn", True
    elif char == "还":
        if after[:1] in ("给", "钱", "书", "了", "清"):
            return "huán", False
    return None


def bare(pinyin: str) -> str:
    """Drop tone marks but keep ü."""
    decomposed = unicodedata.normalize("NFD", pinyin.lower())
    return unicodedata.normalize("NFC", re.sub(f"[{_TONES}]", "", decomposed))


def _really_differs(a: str, b: str) -> bool:
    """True unless the two only disagree about an optional neutral tone."""
    if a == b:
        return False
    return bare(a) != bare(b) or (bare(a) != a and bare(b) != b)


@lru_cache(maxsize=8192)
def readings(char: str) -> tuple[str, ...]:
    """Every reading the character dictionary lists, most common first."""
    return tuple(pypinyin.pinyin(char, heteronym=True)[0])


# When the words next door call for the other reading: word, what comes before, what comes after.
UNLESS = [
    (word, re.compile(rf"(?:{before})$"), re.compile(after), reading)
    for word, before, after, reading in (
        ("地方", "", "戏|剧|色彩|特色|特产|势力|记忆|政府|法院|法规|官|经济|文化|财政|小吃|风味|菜|口音|方言|志|台|媒体|组织|部门|企业|性", "dì fāng"),
        ("把手", "", "伸|放|举|拿|洗|擦|抬|收|缩|插|搭|松|给|机|里|上的|都|也|弄|按|贴|背|摊|张", "bǎ shǒu"),
        ("穿着", "", "打扮|讲究|得体|朴素|整齐|时尚|随便|简单|风格|很|非常|十分", "chuān zhuó"),
        ("穿着", "的", "[，。！？；,.!?;]|$", "chuān zhuó"),
        ("得来", "[做处回当合谈说吃学划聊玩过]", "", "de lái"),
        ("结果", "开花|开始|树|不", "[了，。！？；,.!?;]|$", "jiē guǒ"),
    )
]


@lru_cache(maxsize=1)
def entries() -> dict[str, list[list[str]]]:
    """CC-CEDICT: each word's [pinyin, meaning] pairs, most useful first."""
    return json.loads((VENDOR / "cedict.json").read_text(encoding="utf-8"))


# Not a reading of its own, or not one that is met today.
_MINOR = re.compile(r"\(?(see |(old )?variant of|erhua|used in|old\)|literary\)|archaic\)|dialect\)|Tw\))")


@lru_cache(maxsize=8192)
def _choices(word: str) -> tuple[str, ...]:
    """The different readings a word really has today, most useful first."""
    found = [
        reading
        for reading, meaning in entries().get(word, [])
        if not reading[:1].isupper()
        and len(reading.split()) == len(word)
        and not _MINOR.match(meaning)
    ]
    return tuple(dict.fromkeys(found))


def _lookup(word: str) -> list[tuple[str, bool]] | None:
    if word in SAGES:
        first, last = SAGES[word].split()
        return [(first, True), (last, False)]
    chosen = OVERRIDES.get(word) or EVERYDAY.get(word)
    if chosen:
        return [(p, True) for p in chosen.split()]
    found = _in_dictionaries(word)
    choices = _choices(word)
    if found and len(choices) > 1:
        # Nothing here says which is meant, so mark each character on which they differ.
        shown = " ".join(p for p, _ in found)
        best = (shown if shown in choices else choices[0]).split()
        return [
            (p, len({choice.split()[i] for choice in choices}) == 1) for i, p in enumerate(best)
        ]
    return found


def _only_reading(word: str) -> list[str] | None:
    """The word's reading, if CC-CEDICT gives it a single one. A name doesn't count (Sūn zǐ, who
    wrote The Art of War, is not 孙子 "grandson"), unless it is a different sound: 明朝."""
    choices = _choices(word)
    if len(choices) != 1:
        return None
    only = choices[0].lower().split()
    for reading, _ in entries()[word]:
        name = reading.lower().split()
        if reading[:1].isupper() and len(name) == len(only) and any(map(_really_differs, name, only)):
            return None
    return only


def _in_dictionaries(word: str) -> list[tuple[str, bool]] | None:
    first = [r[0] for r in _BASE[word]] if word in _BASE else None
    second = _cedict()[word].split() if word in _cedict() else None
    only = _only_reading(word)
    if only and (not second or len(second) == len(only)):
        # The phrase list holds one reading per word, sometimes the wrong one. Keep its 儿 (er).
        spoken = ["er" if b == "r" else b for b in second or only]
        second = [b if c == "儿" else a for c, a, b in zip(word, only, spoken)]
        if first and len(first) == len(word):
            return [(b, c == "儿" or not _really_differs(a, b)) for c, a, b in zip(word, first, second)]
        return [(p, True) for p in second]
    if first and second and len(first) == len(second) == len(word):
        # On an optional neutral tone follow CC-CEDICT (xǐhuan rather than xǐhuān).
        return [(a, False) if _really_differs(a, b) else (b, True) for a, b in zip(first, second)]
    only = first or second
    if only and len(only) == len(word):
        return [(p, True) for p in _light_ending(word, only)]
    return None


def _light_ending(word: str, reading: list[str]) -> list[str]:
    """pypinyin's longer words lose light tones: 好消息 ends like 消息, xiāo xi.

    Three characters only. In four, the ending is often another word: 见笑大方 is dà fāng.
    So is the start (打手势 is not 打手 + 势), and 人家 (好人家 is a family, rén jiā).
    """
    end = word[1:]
    if len(word) != 3 or word in entries() or end == "人家":
        return reading
    known = EVERYDAY[end].split() if end in EVERYDAY else _only_reading(end)
    if known and all(a == b or bare(a) == b for a, b in zip(reading[1:], known)):
        return [reading[0], *known]
    return reading


def _common(word: str) -> int:
    jieba.initialize()  # does nothing the second time
    return jieba.dt.FREQ.get(word) or 0


def _word(word: str, before: str, after: str) -> list[tuple[str, bool]]:
    # 一 and 不 change tone in speech and the dictionaries are inconsistent about writing
    # it. Always use the dictionary tone, as textbooks do.
    fixed = {"一": "yī", "不": "bù"}
    return [
        (fixed.get(c, p), sure or c in fixed)
        for c, (p, sure) in zip(word, _raw_word(word, before, after))
    ]


def _split_later(
    word: str, before: str, after: str, found: list[tuple[str, bool]]
) -> list[tuple[str, bool]] | None:
    """黑头发 is 黑 + 头发, not 黑头 + 发. But 成长期 is 成长 + 期, not 成 + 长期, so the commoner
    ending is only believed if it settles a guess, adds a light tone or was chosen by hand."""
    end = word[1:]
    if len(word) != 3 or not _lookup(end) or _common(end) <= _common(word[:2]):
        return None
    other = _word(word[0], before, end) + _word(end, before + word[0], after)
    if other[0][0] != found[0][0] or not all(sure for _, sure in other):
        return None
    lighter = all(a == b or bare(a) == b for (a, _), (b, _) in zip(found, other))
    guessed = not all(sure for _, sure in found)
    return other if guessed or lighter or end in OVERRIDES or end in EVERYDAY else None


def _raw_word(word: str, before: str, after: str) -> list[tuple[str, bool]]:
    if len(word) == 1:
        ruled = _rule(word, before, after)
        if ruled:
            return [ruled]
        if word in SINGLE:
            return [SINGLE[word]]
        return [(readings(word)[0], True)]
    for name, earlier, later, reading in UNLESS:
        if word == name and earlier.search(before) and later.match(after):
            return [(p, True) for p in reading.split()]
    found = _lookup(word)
    if found:
        return found
    # Unknown word: take the longest known piece from the left and carry on.
    for size in range(len(word) - 1, 0, -1):
        head, tail = word[:size], word[size:]
        if size == 1 or _lookup(head):
            found = _word(head, before, tail) + _word(tail, before + head, after)
            return _split_later(word, before, after, found) or found
    raise AssertionError("unreachable")


def annotate(text: str) -> list[Syllable]:
    """One Syllable per character of ``text`` (also for punctuation)."""
    text = unicodedata.normalize("NFKC", text) if _has_radicals(text) else text
    words = list(jieba.cut(text))
    out: list[Syllable] = []
    for i, word in enumerate(words):
        for run in re.findall(r"[\u3400-\u9fff]+|[^\u3400-\u9fff]+", word):
            if not HANZI.match(run):
                out += [Syllable(c) for c in run]
                continue
            before = words[i - 1] if i else ""
            after = words[i + 1] if i + 1 < len(words) else ""
            out += [
                Syllable(c, p, sure, run)
                for c, (p, sure) in zip(run, _word(run, before, after))
            ]
    return _read_in_context(text, out)


def _read_in_context(text: str, syllables: list[Syllable]) -> list[Syllable]:
    done = set()
    for pattern, reading, sure in _CONTEXT:
        for match in pattern.finditer(text):
            i = match.start(1)
            s = syllables[i]
            if i not in done and (len(s.word) == 1 or not _lookup(s.word)):
                done.add(i)
                syllables[i] = replace(s, pinyin=reading, sure=sure)
    return syllables


def _has_radicals(text: str) -> bool:
    # Some decks contain look-alike radicals (⼯ U+2F2F instead of 工).
    return any("\u2e80" <= c <= "\u2fdf" for c in text)


def ruby_html(
    text: str,
    dropped: dict[int, str] | None = None,
    read=None,
    **marks: list[tuple[int, int]],
) -> str:
    """HTML with pinyin above each character.

    Guessed readings get class "unsure". ``marks`` maps a class name to the (start, end)
    spans that should have it: ``ruby_html(text, new=[(0, 2)])``. ``dropped`` maps a place in
    the text to characters to show there crossed out; they don't affect the pinyin. ``read``
    gives the readings, instead of ``annotate``.
    """
    parts = []
    # Each character gets its own line through it: one long line would miss most of them.
    crossed = {
        i: "".join(f"<del>{html.escape(piece)}</del>" for piece in PIECE.findall(gone))
        for i, gone in (dropped or {}).items()
    }
    marked = {
        name: {i for start, end in spans for i in range(start, end)}
        for name, spans in marks.items()
    }
    for i, s in enumerate((read or annotate)(text)):
        parts.append(crossed.get(i, ""))
        if not s.pinyin:
            parts.append(html.escape(s.char).replace("\n", "<br>"))
            continue
        classes = [name for name, places in marked.items() if i in places]
        if not s.sure:
            classes.append("unsure")
        attrs = f' class="{" ".join(classes)}"' if classes else ""
        parts.append(f"<ruby{attrs}>{s.char}<rt>{html.escape(s.pinyin)}</rt></ruby>")
    parts.append(crossed.get(len(text), ""))
    # Keep closing punctuation on the same line as the character before it.
    return re.sub(
        r"(<ruby[^>]*>(?:(?!</ruby>).)*</ruby>[，。！？；：、”’）》…]+)",
        r'<span class="keep">\1</span>',
        "".join(parts),
    )


# --- keeping the model's own pinyin out -------------------------------------------

_LATIN_WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*")
_SYLLABLE = re.compile(
    r"(?:(?![bpfw]e(?![in]))(?:zh|ch|sh|[bpmfdtnlgkhjqxrzcsyw])?"
    r"(?:iang|iong|uang|ueng|ang|eng|ing|ong|ian|iao|uai|uan|van|üan|"
    r"ai|ei|ao|ou|an|en|er|ia|ie|iu|in|ua|uo|ui|un|üe|ue|ün|a|o|e|i|u|ü)r?)+"
)


def is_pinyin(word: str) -> bool:
    """True if ``word`` could be pinyin, with or without tone marks."""
    return bool(_SYLLABLE.fullmatch(re.sub("['’]", "", bare(word))))


def _is_toned_pinyin(word: str) -> bool:
    return bare(word) != unicodedata.normalize("NFC", word.lower()) and is_pinyin(word)


_TONELESS = re.compile(r"([\u3400-\u9fff]+)\s*[(（]([a-zü'’ ]+)[)）]", re.IGNORECASE)


def _drop_toneless(match: re.Match) -> str:
    """的 (de) becomes 的, but 一 (one) stays: only a real reading of the word is removed."""
    letters = re.sub(r"[^a-zü]", "", match[2].lower())
    endings = {""}
    for char in reversed(match[1]):
        endings = {
            bare(r) + e for r in readings(char) for e in endings if letters.endswith(bare(r) + e)
        }
        if letters in endings:
            return match[1]
    return match[0]


def strip_model_pinyin(text: str) -> str:
    """Remove any pinyin the model wrote despite being told not to."""
    text = _TONELESS.sub(_drop_toneless, text)
    text = _LATIN_WORD.sub(lambda m: "\0" if _is_toned_pinyin(m[0]) else m[0], text)
    text = re.sub(r"\s*[(（\[]\s*\0(?:[\s,;/·-]*\0)*\s*[)）\]]", "", text)
    return re.sub(r"[ \t]*\0", "", text)
