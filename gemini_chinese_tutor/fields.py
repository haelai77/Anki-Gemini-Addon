"""Finds which field of a card holds the Chinese word, and which one its meaning.

People name their fields in many ways, so this goes by what is in them first and by their
names second. A choice made in the panel always wins.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, replace
from statistics import median

from .known_words import clean
from .pinyin_tools import HANZI, annotate, bare, entries, is_pinyin

SAMPLE = 300  # notes looked at for each note type
LONGEST = 10  # characters; anything longer is a sentence

# Names only settle close calls, such as Simplified and Traditional, or Word and Synonyms.
_WORD_YES = re.compile(r"hanzi|simplified|chinese|mandarin|word|vocab|character|汉字|简体|中文|生词|单词", re.I)
_WORD_NO = re.compile(
    r"trad|繁|sentence|example|例|pinyin|拼音|zhuyin|measure|classifier|量词|radical|部首|component"
    r"|synonym|antonym|similar|related|近义|反义|hint|colou?r|tone|usage|note",
    re.I,
)
_MEANING_YES = re.compile(r"meaning|english|definition|translation|gloss|意思|英文|释义", re.I)
_MEANING_NO = re.compile(
    r"sentence|example|例|pinyin|拼音|hint|note|type|speech|\bpos\b|story|url|link|audio|sound"
    r"|image|mnemonic|level|source|usage|\bid\b",
    re.I,
)
# Japanese and Korean decks use Chinese characters too.
_KANA_HANGUL = re.compile(r"[\u3041-\u3096\u30a1-\u30fa\uac00-\ud7af]")
_OTHER_LANGUAGE = re.compile(r"kanji|hanja|japanese|日本語|\bkana\b|furigana|romaji", re.I)

_BRACKETS = re.compile(r"\([^()]*\)|\[[^\[\]]*\]|【[^【】]*】|「[^「」]*」|《[^《》]*》")
_LETTERS = re.compile(r"[^\W\d_]")
_EDGES = " .。!?…~:·'\"“”‘’-–—*•()[]"
_PARTS = re.compile(r"[;,/|\n、]|\s[-–—=]\s")
# Pinyin stuck to the word goes, but the letters in 卡拉OK and 越A越B stay.
_STUCK_PINYIN = re.compile(r"(?=[^\W\d_]*[^\W\d_A-Z\u3400-\u9fff])[^\W\d_\u3400-\u9fff]{2,}\d?")


@dataclass(frozen=True)
class Fields:
    """Positions of the fields to read. Later ones are used if the earlier ones are empty."""

    names: tuple[str, ...] = ()
    word: tuple[int, ...] = ()
    meaning: tuple[int, ...] = ()
    strict: bool = True  # skip Chinese that is part of other text
    chosen: int | None = None  # the field you chose, which is read more freely
    skip_other_languages: bool = True
    other_language: bool = False  # the whole note type looks Japanese or Korean

    def is_other_language(self, values: Sequence[str]) -> bool:
        """True for a Japanese or Korean card, whose characters are not Chinese words."""
        return self.other_language or (
            self.skip_other_languages and bool(_KANA_HANGUL.search(" ".join(map(clean, values))))
        )

    def read(self, values: Sequence[str]) -> tuple[str, str]:
        """A note's Chinese word, empty if it has none, and its meaning."""
        if self.is_other_language(values):
            return "", ""
        for place in self.word:
            if word := word_in(values[place], self.strict and place != self.chosen):
                return word, self.read_meaning(values, place, word)[1]
        return "", ""

    def read_meaning(self, values: Sequence[str], word_place: int, word: str) -> tuple[int, str]:
        """Which field the meaning comes from (-1 for none) and its text."""
        for place in sorted(self.meaning, key=lambda place: place == word_place):
            text = _translation(values[place], word) if place == word_place else clean(values[place])
            if text:
                return place, text[:200]
        return -1, ""


def word_in(field: str, strict: bool = True) -> str:
    """The Chinese word in a field that may also hold pinyin, a translation or a sentence.

    ``strict`` leaves out Chinese in the middle of other text, and sentences.
    """
    text = clean(field)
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
        found = [word for word in found if len(word) <= LONGEST]
    # An example sentence may come before the word, so a word from the dictionary goes first.
    return next((word for word in found if word in entries()), found[0] if found else "")


def _translation(field: str, word: str) -> str:
    """The translation in a field that also holds the word, without its pinyin."""
    pinyin = _pinyin(word)
    text = re.sub(r"[\u3400-\u9fff]+", " ", clean(field))
    parts = (part.strip(_EDGES + "=。？！") for part in re.split(r"[;|\n]|\(\s*\)", text))
    return "; ".join(p for p in parts if _letters(p) not in ("", pinyin) and not _all_toned(p))


def options(found: Fields, values: Sequence[str]) -> tuple[list, list]:
    """What you can choose from on this card: [field name, text, in use?] for words and meanings."""
    word, _ = found.read(values)
    words: dict[str, int] = {}
    for place in dict.fromkeys([*found.word, *range(len(values))]):
        # The word in use is shown as it is, even if a free choice would read more.
        there = word if word and word_in(values[place]) == word else word_in(values[place], False)
        if there:
            words.setdefault(there, place)
    used = found.read_meaning(values, words[word], word)[0] if word else -1
    meanings: dict[str, int] = {}
    for place in sorted(range(len(values)), key=lambda place: place != used):
        text = _translation(values[place], word)
        if text and not HANZI.search(values[place]):
            text = clean(values[place])
        if text and not re.match(r"https?:|/\w", text):
            meanings.setdefault(text, place)
    return (
        [[found.names[p], text, text == word] for text, p in sorted(words.items(), key=lambda w: w[1])],
        [[found.names[p], text, p == used] for text, p in sorted(meanings.items(), key=lambda m: m[1])],
    )


def _pinyin(word: str) -> str:
    """The word's pinyin as plain letters."""
    return _letters("".join(s.pinyin or "" for s in annotate(word)))


def _letters(text: str) -> str:
    return re.sub(r"[\W\d_]", "", bare(text))


def _all_toned(text: str) -> bool:
    """A sentence in pinyin: most of its words have tone marks, unlike French or Spanish."""
    words = re.findall(r"[^\W\d_]+", text)
    return sum(is_pinyin(w) and bare(w) != w.lower() for w in words) * 3 > len(words) * 2


def _reads_as_pinyin(text: str) -> bool:
    """True if every word in ``text`` could be pinyin, with tone marks, numbers or neither."""
    words = re.findall(r"[^\W\d_]+", text.replace("'", "").replace("’", ""))
    return bool(words) and all(is_pinyin(word) for word in words)


def _has_pinyin_tones(text: str) -> bool:
    """Tone marks other than ā, which Japanese in Latin letters uses as well."""
    return any(
        is_pinyin(w) and re.search(r"[áéíóúǘǎěǐǒǔǚàèìòùǜ]", w.lower()) and bare(w) != w.lower()
        for w in re.findall(r"[^\W\d_]+", text)
    )


def guess(names: Sequence[str], notes: Sequence[Sequence[str]], type_name: str = "") -> Fields:
    """Choose the fields by looking at ``notes``, each a list of raw field texts."""
    names = tuple(names)
    cleaned = [[clean(value) for value in note] for note in notes]
    with_pinyin = sum(any(map(_has_pinyin_tones, note)) for note in cleaned)
    chinese = with_pinyin * 3 >= len(notes) > 0  # pinyin shows the deck is for learning Chinese
    if not chinese:
        if any(map(_OTHER_LANGUAGE.search, (type_name, *names))):
            return Fields(names, other_language=True)
        keep = [i for i, note in enumerate(cleaned) if not _KANA_HANGUL.search(" ".join(note))]
        notes, cleaned = [notes[i] for i in keep], [cleaned[i] for i in keep]
    if not notes:
        return Fields(names)

    words = _score_words(names, notes, strict=True)
    # Then cards such as "What does 学习 mean?", if nearly all of them hold a real word.
    strict = True
    read = sum(any(word_in(note[place]) for place in words) for note in notes)
    if len(notes) >= 5 and read * 2 < len(notes):
        if freely := _score_words(names, notes, strict=False):
            words, strict = freely, False

    readings = [
        {_pinyin(w) for place in words if (w := word_in(note[place], strict))} for note in notes
    ]
    meanings = {}
    for place, name in enumerate(names):
        there = [
            (note[place], reading)
            for note, reading in zip(cleaned, readings)
            if re.search(r"[^\W\d_\u3400-\u9fff]{2,}", note[place])
        ]
        texts = [text for text, _ in there]
        links = sum(bool(re.match(r"https?:|/\w", t)) for t in texts)
        pinyin = sum(
            _all_toned(text) or _letters(re.sub(r"[\u3400-\u9fff]", "", text)) in reading
            for text, reading in there
        )
        if len(texts) * 5 < len(notes) or (links + pinyin) * 2 > len(texts) or _repeats(texts):
            continue
        length = min(median(len(t) for t in texts), 100) / 100  # a sentence is the example's
        meanings[place] = len(texts) / len(notes) - length + _named(name, _MEANING_YES, _MEANING_NO)

    def ranked(scores: dict[int, float]) -> tuple[int, ...]:
        return tuple(sorted(scores, key=lambda place: (-scores[place], place)))

    return Fields(names, ranked(words), ranked(meanings), strict, skip_other_languages=not chinese)


def _score_words(names: Sequence[str], notes: Sequence[Sequence[str]], strict: bool) -> dict[int, float]:
    """How likely each field is to hold the word, leaving out those that can't."""
    scores = {}
    for place, name in enumerate(names):
        found = [w for note in notes if (w := word_in(note[place], strict))]
        real = sum(w in entries() for w in found)
        enough = real * 3 >= len(found) and len(found) * 5 >= len(notes)
        if not strict:
            enough = real * 5 >= len(notes) * 4
        # Few different ones means a measure word or a word type, not the word itself.
        if enough and not _repeats(found):
            scores[place] = (len(found) + real) / len(notes) + _named(name, _WORD_YES, _WORD_NO)
    return scores


def _repeats(texts: list[str]) -> bool:
    return len(texts) >= 6 and len(set(texts)) * 3 < len(texts)


def _named(name: str, yes: re.Pattern, no: re.Pattern) -> float:
    return -1 if no.search(name) else 0.5 if yes.search(name) else 0


def choose(
    found: Fields, word: str | None, meaning: str | None, any_language: bool = False
) -> Fields:
    """Apply what you chose in the panel.

    ``word`` and ``meaning`` are field names, or None for automatic; no meaning is "".
    ``any_language`` also uses cards that look Japanese or Korean.
    """
    if any_language:
        found = replace(found, skip_other_languages=False, other_language=False)
    if word in found.names:
        first = found.names.index(word)
        # The others stay as a fallback, for cards that have the word somewhere else.
        others = tuple(place for place in found.word if place != first)
        found = replace(found, word=(first, *others), chosen=first)
    if meaning == "":
        found = replace(found, meaning=())
    elif meaning in found.names:
        found = replace(found, meaning=(found.names.index(meaning),))
    return found


def for_note_type(col, note_type: dict) -> Fields:
    # Only notes with Chinese in them: "Basic" may hold many other subjects. The odd ordering
    # spreads the sample over all your decks, and is the same every time.
    rows = col.db.list(
        "select flds from notes where mid = ? and flds glob ? "
        "order by (id % 100003) * 7919 % 100003 limit ?",
        note_type["id"],
        "*[\u3400-\u9fff]*",
        SAMPLE,
    )
    names = [f["name"] for f in note_type["flds"]]
    return guess(names, [row.split("\x1f") for row in rows], note_type["name"])
