"""Dictionary-based pinyin. Every reading shown comes from a dictionary, never from AI.

Two dictionaries (pypinyin's phrase data and CC-CEDICT) are looked up word by word,
after jieba has split the sentence. Characters that have several readings and stand
alone are settled by small grammar rules. Whatever is still a guess is returned with
``sure=False`` so the UI can say so. For those, Gemini may say which of the dictionary's
readings its own text means (``choices``); it can't add a reading or change a sure one.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable, Sequence
from dataclasses import replace

from .cedict import Cedict
from .pinyin_rules import PinyinRules
from .syllable import HANZI, Syllable
from .word_reader import WordReader


class PinyinAnnotator:
    """Turns a text into syllables."""

    def __init__(self, cedict: Cedict, word_reader: WordReader) -> None:
        self._cedict = cedict
        self._word_reader = word_reader

    def annotate(self, text: str, choices: Iterable[Sequence[str]] = ()) -> list[Syllable]:
        """One Syllable per character of ``text`` (also for punctuation).

        ``choices`` are [phrase, character, pinyin]: which reading a character has in that phrase.
        """
        text = unicodedata.normalize("NFKC", text) if _has_radicals(text) else text
        words = self._word_reader.split(text)
        syllables: list[Syllable] = []
        for i, word in enumerate(words):
            for run in re.findall(r"[\u3400-\u9fff]+|[^\u3400-\u9fff]+", word):
                if not HANZI.match(run):
                    syllables += [Syllable(char) for char in run]
                    continue
                before = words[i - 1] if i else ""
                after = words[i + 1] if i + 1 < len(words) else ""
                syllables += [
                    Syllable(char, pinyin, sure, run)
                    for char, (pinyin, sure) in zip(run, self._word_reader.read(run, before, after))
                ]
        self._apply_context(text, syllables)
        self._apply_choices(text, syllables, choices)
        return syllables

    def word_spans(self, text: str) -> list[tuple[int, int]]:
        """(start, end) of each Chinese word."""
        spans = []
        syllables = self.annotate(text)
        i = 0
        while i < len(syllables):
            if syllables[i].pinyin:
                size = len(syllables[i].word)
                spans.append((i, i + size))
                i += size
            else:
                i += 1
        return spans

    def _apply_context(self, text: str, syllables: list[Syllable]) -> None:
        """Correct characters whose reading depends on more than the words next door."""
        done = set()
        for place, reading, sure in PinyinRules.for_text(text):
            syllable = syllables[place]
            stands_alone = len(syllable.word) == 1 or not self._word_reader.look_up(syllable.word)
            if place not in done and stands_alone:
                done.add(place)
                syllables[place] = replace(syllable, pinyin=reading, sure=sure)

    def _apply_choices(
        self, text: str, syllables: list[Syllable], choices: Iterable[Sequence[str]]
    ) -> None:
        """Settle guesses with ``choices``, if the dictionary has that reading.

        Two that agree are nearly always right. If the choice differs from the rules' guess it is
        usually right, but not always, so it stays marked as a guess.
        """
        for place, wanted in _places_of(choices, text).items():
            syllable = syllables[place]
            if len(wanted) != 1 or (syllable.sure and not self._may_be_doubted(syllable)):
                continue
            (pinyin,) = wanted
            start, options = self._options(syllables, place)
            fitting = [reading for reading in options if reading[place - start] == pinyin]
            if syllable.sure and (pinyin == syllable.pinyin or len(options[0]) > 1):
                continue
            if len(fitting) == 1:  # the whole word, so that 分子 never mixes two readings
                for i, chosen in enumerate(fitting[0], start):
                    guess = syllables[i]
                    syllables[i] = replace(guess, pinyin=chosen, sure=chosen == guess.pinyin)

    def _may_be_doubted(self, syllable: Syllable) -> bool:
        """Only the usual reading of a character on its own, not one that a rule chose."""
        char, word = syllable.char, syllable.word
        if char not in PinyinRules.DOUBTED:
            return False
        usual, *_ = PinyinRules.SINGLE.get(char) or self._word_reader.character_readings(char)
        in_a_word = len(word) > 1 and self._cedict.readings_of(word)
        return syllable.pinyin == usual and not in_a_word

    def _options(self, syllables: list[Syllable], place: int) -> tuple[int, list[list[str]]]:
        """Where the word around a character starts, and the readings the dictionary gives it."""
        word = syllables[place].word
        if len(word) > 1 and (
            readings := PinyinRules.UNSURE_WORDS.get(word) or self._cedict.readings_of(word)
        ):
            for start in range(max(place - len(word) + 1, 0), place + 1):
                here = syllables[start : start + len(word)]
                if "".join(syllable.char for syllable in here) == word:
                    return start, [reading.split() for reading in readings]
        listed = dict.fromkeys(
            reading for reading, _ in self._cedict.entries.get(syllables[place].char, [])
        )
        return place, [[reading] for reading in listed if not reading[:1].isupper()] or [[""]]


def _places_of(choices: Iterable[Sequence[str]], text: str) -> dict[int, set[str]]:
    """The readings wanted at each place in the text."""
    wanted: dict[int, set[str]] = {}
    for phrase, char, pinyin in choices:
        starts = [match.start() for match in re.finditer(re.escape(phrase), text)] if phrase else []
        # 倒了一杯水，杯子倒了 and 背在背上: it doesn't say which one is meant.
        if len(starts) != 1 or (phrase.count(char) > 1 and not _is_doubled(phrase, char)):
            continue
        for place in range(starts[0], starts[0] + len(phrase)):
            if text[place] == char:
                wanted.setdefault(place, set()).add(pinyin)
    return wanted


def _is_doubled(phrase: str, char: str) -> bool:
    """数数, 数一数 and 数了数 have one reading."""
    return phrase.count(char) == 2 and bool(re.search(f"{char}[一了]?{char}", phrase))


def _has_radicals(text: str) -> bool:
    # Some decks contain look-alike radicals (⼯ U+2F2F instead of 工).
    return any("\u2e80" <= char <= "\u2fdf" for char in text)
