"""The words you know, and which words of a text are new to you."""

from __future__ import annotations

from collections.abc import Set

from ..mandarin.cedict import Cedict
from ..mandarin.er_ending import ErEnding
from ..mandarin.pinyin_annotator import PinyinAnnotator

NUMBERS = "一二两三四五六七八九十百千万零半第几"
# Words that glue sentences together; not worth flagging as new vocabulary.
GLUE = set("的了吗呢吧啊得地着过们个是在和也不没有我你他她它这那")
# Endings whose meaning is plain once you know them and the verb: 还给, 进去, 搬到, 吃完.
# 上 and 下 are left out because of words like 马上.
VERB_ENDINGS = set("给去来到完")
# Everyday short forms of longer words.
SHORT_FOR = {
    "帮": ("帮忙", "帮助"),
    "忘": ("忘记",),
    "周": ("星期",),
}


class Vocabulary:
    """A fixed set of words you know. Learning more gives a new ``Vocabulary``."""

    def __init__(
        self, cedict: Cedict, annotator: PinyinAnnotator, words: Set[str] = frozenset()
    ) -> None:
        self._cedict = cedict
        self._annotator = annotator
        self.words = words

    def with_words(self, words: Set[str]) -> Vocabulary:
        """These words as well."""
        return Vocabulary(self._cedict, self._annotator, self.words | words)

    def is_known(self, word: str) -> bool:
        """True if you have studied the word, or can tell what it means from what you have."""
        known = self.words
        if word in known or word in GLUE or all(char in NUMBERS for char in word):
            return True
        if any(full in known for full in (ErEnding.longer_form(word), *SHORT_FOR.get(word, ()))):
            return True
        if len(word) > 1 and word[-1] == "的" and self.is_known(word[:-1]):  # 真的
            return True
        if len(word) == 1:
            return False
        if word[:-1] in ("星期", "周", "礼拜") and word[-1] in "一二三四五六日天":
            return self.is_known(word[:-1])
        if word[-1] in VERB_ENDINGS and word[-1] in known and word[:-1] in known:
            return True
        head, tail = word[0], word[1:]
        if head in NUMBERS + "这那哪每" and (tail in known or tail in GLUE):  # 这次, 一个
            return True
        if head in "不没很太" and self.is_known(tail):  # 不去, 很多
            return True
        if len(set(word)) == 1 and head in known:  # 看看
            return True
        return False

    def new_words(self, text: str) -> list[str]:
        """Words in ``text`` you have not studied, in order, without repeats."""
        return list(dict.fromkeys(text[start:end] for start, end in self.new_spans(text)))

    def new_spans(self, text: str) -> list[tuple[int, int]]:
        """Where the words you have not studied are."""
        entries = self._cedict.entries
        found = []
        for start, end in self._annotator.word_spans(text):
            word = text[start:end]
            if self.is_known(word):
                continue
            # Real words such as 马上 can't be explained by their parts, so only try others.
            if word not in entries and self._is_made_of_known_words(word):
                continue
            # The splitter sometimes joins neighbours (今天天气): check real words separately.
            while start < end:
                sizes = range(end - start, 1, -1)
                size = next((size for size in sizes if text[start : start + size] in entries), 1)
                if not self.is_known(text[start : start + size]):
                    found.append((start, start + size))
                start += size
        return found

    def _is_made_of_known_words(self, text: str) -> bool:
        """True if ``text`` splits completely into words you know: 新手机 = 新 + 手机."""
        return not text or any(
            self.is_known(text[:size]) and self._is_made_of_known_words(text[size:])
            for size in range(1, len(text) + 1)
        )
