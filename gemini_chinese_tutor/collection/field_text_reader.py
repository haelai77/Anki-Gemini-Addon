"""Gets the word or the translation out of one field of a card, whatever else is in there."""

from __future__ import annotations

import html
import re
import unicodedata

from ..mandarin.cedict import Cedict
from ..mandarin.pinyin_annotator import PinyinAnnotator
from ..mandarin.pinyin_spelling import PinyinSpelling
from ..mandarin.syllable import HANZI

LONGEST_WORD = 10  # characters; anything longer is a sentence

_BRACKETS = re.compile(r"\([^()]*\)|\[[^\[\]]*\]|【[^【】]*】|「[^「」]*」|《[^《》]*》")
_LETTERS = re.compile(r"[^\W\d_]")
_EDGES = " .。!?…~:·'\"“”‘’-–—*•()[]"
_PARTS = re.compile(r"[;,/|\n、]|\s[-–—=]\s")
# Pinyin stuck to the word goes, but the letters in 卡拉OK and 越A越B stay.
_STUCK_PINYIN = re.compile(r"(?=[^\W\d_]*[^\W\d_A-Z\u3400-\u9fff])[^\W\d_\u3400-\u9fff]{2,}\d?")


class FieldTextReader:
    """Reads the raw text of a field, which may hold HTML, pinyin, sentences and labels."""

    def __init__(self, cedict: Cedict, annotator: PinyinAnnotator) -> None:
        self._cedict = cedict
        self._annotator = annotator

    @staticmethod
    def plain_text(field: str) -> str:
        """The field without its formatting and sounds."""
        field = re.sub(r"<li>|<br ?/?>", "; ", field)
        text = html.unescape(re.sub(r"<[^>]+>|\[sound:[^\]]*\]", "", field))
        return unicodedata.normalize("NFKC", text).strip(" ;\n\t")

    def word_in(self, field: str, strict: bool = True) -> str:
        """The Chinese word in a field that may also hold pinyin, a translation or a sentence.

        ``strict`` leaves out Chinese in the middle of other text, and sentences.
        """
        text = self.plain_text(field)
        if not HANZI.search(text):
            return ""
        outside = _BRACKETS.sub(" ", text)
        if HANZI.search(outside):
            text = outside
        found = []
        for part in _PARTS.split(text):
            other_text = False
            for piece in part.split():
                if HANZI.search(piece):
                    if not (strict and other_text):
                        found.append(_STUCK_PINYIN.sub("", piece).strip(_EDGES))
                elif _LETTERS.search(piece) and not _reads_as_pinyin(piece):
                    other_text = True
        if strict:
            found = [word for word in found if len(word) <= LONGEST_WORD]
        # An example sentence may come before the word, so a word from the dictionary goes first.
        in_dictionary = (word for word in found if word in self._cedict.entries)
        return next(in_dictionary, found[0] if found else "")

    def translation_in(self, field: str, word: str) -> str:
        """The translation in a field that also holds the word, without its pinyin."""
        pinyin = self.pinyin_letters(word)
        text = re.sub(r"[\u3400-\u9fff]+", " ", self.plain_text(field))
        parts = (part.strip(_EDGES + "=。？！") for part in re.split(r"[;|\n]|\(\s*\)", text))
        return "; ".join(
            part
            for part in parts
            if self.letters(part) not in ("", pinyin) and not self.is_toned_pinyin(part)
        )

    def pinyin_letters(self, word: str) -> str:
        """The word's pinyin as plain letters."""
        return self.letters("".join(s.pinyin or "" for s in self._annotator.annotate(word)))

    @staticmethod
    def letters(text: str) -> str:
        return re.sub(r"[\W\d_]", "", PinyinSpelling.without_tones(text))

    @staticmethod
    def is_toned_pinyin(text: str) -> bool:
        """A sentence in pinyin: most of its words have tone marks, unlike French or Spanish."""
        words = _latin_words(text)
        return sum(map(_has_tone_mark, words)) * 3 > len(words) * 2

    @staticmethod
    def has_pinyin_tones(text: str) -> bool:
        """Tone marks other than ā, which Japanese in Latin letters uses as well."""
        return any(
            _has_tone_mark(word) and re.search(r"[áéíóúǘǎěǐǒǔǚàèìòùǜ]", word.lower())
            for word in _latin_words(text)
        )


def _latin_words(text: str) -> list[str]:
    return re.findall(r"[^\W\d_]+", text)


def _has_tone_mark(word: str) -> bool:
    return PinyinSpelling.is_pinyin(word) and PinyinSpelling.without_tones(word) != word.lower()


def _reads_as_pinyin(text: str) -> bool:
    """True if every word in ``text`` could be pinyin, with tone marks, numbers or neither."""
    words = _latin_words(text.replace("'", "").replace("’", ""))
    return bool(words) and all(map(PinyinSpelling.is_pinyin, words))
