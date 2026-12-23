"""Collects the words you have learned and spots the ones you have not."""

from __future__ import annotations

import html
import re
import unicodedata
from collections.abc import Set
from dataclasses import dataclass

from .dictionary import entries, word_spans

NUMBERS = "一二两三四五六七八九十百千万零半第几"
# Words that glue sentences together; not worth flagging as new vocabulary.
GLUE = set("的了吗呢吧啊得地着过们个是在和也不没有我你他她它这那")
# Endings whose meaning is plain once you know them and the verb: 还给, 进去, 搬到, 吃完.
# 上 and 下 are left out because of words like 马上.
VERB_ENDINGS = set("给去来到完")
# Everyday short forms of longer words.
SHORT_FOR = {"帮": ("帮忙", "帮助"), "忘": ("忘记",), "周": ("星期",)}


@dataclass(frozen=True)
class Word:
    hanzi: str
    lapses: int  # times you forgot it after learning it
    interval_days: int  # Anki's longest current gap between reviews of it


def counts_as_known(word: Word) -> bool:
    """Decides which studied words Gemini may treat as yours.

    ``studied_words`` only yields words with at least one review, so returning True
    means "seen once is enough". A stricter rule, such as an interval of 7+ days,
    gives easier texts made only of words you hold firmly.
    """
    return True


def clean(field: str) -> str:
    field = re.sub(r"<li>|<br ?/?>", "; ", field)
    text = html.unescape(re.sub(r"<[^>]+>|\[sound:[^\]]*\]", "", field))
    return unicodedata.normalize("NFKC", text).strip(" ;\n\t")


def studied_words(col, search: str, hanzi_field: str) -> list[Word]:
    """Every word with a reviewed card matching ``search`` (empty = whole collection)."""
    ids = ",".join(map(str, col.find_cards(f"({search}) -is:new" if search else "-is:new")))
    positions = {}
    for m in col.models.all():
        names = [f["name"] for f in m["flds"]]
        if hanzi_field in names:
            positions[m["id"]] = names.index(hanzi_field)
    found: dict[str, Word] = {}
    rows = col.db.execute(
        "select n.mid, n.flds, sum(c.lapses), max(c.ivl) from cards c "
        f"join notes n on n.id = c.nid where c.id in ({ids}) group by n.id"
    )
    for mid, flds, lapses, interval in rows:
        if mid not in positions:
            continue
        hanzi = clean(flds.split("\x1f")[positions[mid]])
        if re.fullmatch(r"[\u3400-\u9fff]+", hanzi):
            old = found.get(hanzi)
            if not old or old.interval_days < interval:
                found[hanzi] = Word(hanzi, lapses, max(interval, 0))
    return list(found.values())


def known_set(col, search: str, hanzi_field: str) -> frozenset[str]:
    return frozenset(
        w.hanzi for w in studied_words(col, search, hanzi_field) if counts_as_known(w)
    )


def is_known(word: str, known: Set[str]) -> bool:
    if word in known or word in GLUE or all(c in NUMBERS for c in word):
        return True
    if any(full in known for full in SHORT_FOR.get(word, ())):
        return True
    if len(word) > 1 and word[-1] == "的" and is_known(word[:-1], known):  # 真的
        return True
    if len(word) == 1:
        return False
    if word[:-1] in ("星期", "周", "礼拜") and word[-1] in "一二三四五六日天":
        return is_known(word[:-1], known)
    if word[-1] in VERB_ENDINGS and word[-1] in known and word[:-1] in known:
        return True
    head, tail = word[0], word[1:]
    if head in NUMBERS + "这那哪每" and (tail in known or tail in GLUE):  # 这次, 一个
        return True
    if head in "不没很太" and is_known(tail, known):  # 不去, 很多
        return True
    if len(set(word)) == 1 and head in known:  # 看看
        return True
    return False


def new_words(text: str, known: Set[str]) -> list[str]:
    """Words in ``text`` you have not studied, in order, without repeats."""
    return list(dict.fromkeys(text[s:e] for s, e in new_spans(text, known)))


def _made_of(text: str, known: Set[str]) -> bool:
    """True if ``text`` splits completely into words you know: 新手机 = 新 + 手机."""
    return not text or any(
        is_known(text[:n], known) and _made_of(text[n:], known) for n in range(1, len(text) + 1)
    )


def new_spans(text: str, known: Set[str]) -> list[tuple[int, int]]:
    """Where the words you have not studied are."""
    found = []
    for start, end in word_spans(text):
        if is_known(text[start:end], known):
            continue
        # Real words such as 马上 can't be explained by their parts, so only try others.
        if text[start:end] not in entries() and _made_of(text[start:end], known):
            continue
        # The splitter sometimes joins neighbours (今天天气): check real words separately.
        while start < end:
            size = next(
                (n for n in range(end - start, 1, -1) if text[start : start + n] in entries()), 1
            )
            if not is_known(text[start : start + size], known):
                found.append((start, start + size))
            start += size
    return found
