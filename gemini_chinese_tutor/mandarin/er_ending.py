"""The 儿 that the north adds to words, and the south leaves out."""

from __future__ import annotations

import re

# Not in 这儿子, where 儿 belongs to the next word.
_NOT_A_CHILD = "(?![子女童孙媳科歌])"
_PLACE = re.compile(f"([哪这那])儿{_NOT_A_CHILD}")
_ENDING = re.compile(f"([点会玩])儿{_NOT_A_CHILD}")


class ErEnding:
    """Turns 一会儿 into 一会 and 哪儿 into 哪里. Words such as 女儿 stay as they are."""

    @classmethod
    def remove(cls, text: str, keep: str = "") -> str:
        """``keep`` is a word to leave alone: the one on your card."""
        if "儿" in keep:
            return keep.join(cls.remove(part) for part in text.split(keep))
        return _ENDING.sub(r"\1", _PLACE.sub(r"\1里", text))

    @classmethod
    def remove_from(cls, passage: dict, keep: str) -> bool:
        """Change a text and the readings Gemini chose for it. True if there was anything to do."""
        chinese = cls.remove(passage["chinese"], keep)
        if chinese == passage["chinese"]:
            return False
        passage["chinese"] = chinese
        passage["readings"] = [
            [cls.remove(phrase, keep), char, pinyin]
            for phrase, char, pinyin in passage.get("readings", [])
            if char in chinese
        ]
        return True

    @staticmethod
    def longer_form(word: str) -> str:
        """一会儿 for 一会: the same word as the north says it. Empty if there is none."""
        if word in ("哪里", "这里", "那里"):
            return word[0] + "儿"
        return word + "儿" if word == "玩" or (len(word) > 1 and word[-1] in "点会") else ""
