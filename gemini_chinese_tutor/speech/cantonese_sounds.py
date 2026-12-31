"""How the Cantonese voice writes jyutping."""

from __future__ import annotations

import re

from .sound import Sound

# The sounds the voice knows, English ones too. It wants their numbers, counted from 0. The second
# comes before a vowel that starts a syllable.
_ALL = (
    "_", "",
    *"V aa aai aak aam aan aang aap aat aau ae ah ai ak am an ang ao ap at au aw ay b c ch d dh e "
    "eh ei ek em eng eoi eon eot ep er eu ey f g gw h hh i ih ik im in ing ip it iu iy j jh k kw l "
    "m n ng o oe oek oeng oi ok on ong ot ou ow oy p r s sh t th u uh ui uk un ung ut uw w y yu yun "
    "yut z zh ! ? … , . ' -".split(),
)  # fmt: skip
NUMBERS = {sound: number for number, sound in enumerate(_ALL)}
_NO_TONE = 4  # the voice counts the four of English first
_PAUSES = {"，": ",", "。": ".", "！": "!", "？": "?"}
_INITIAL = re.compile("(?:gw|kw|ng|[bpmfdtnlgkhwzcsj])(?=.)|")
# Rare endings that the voice wasn't taught: the nearest it knows.
_ODD = {"a": "aa", "en": "e n", "eo": "oe", "et": "e t", "oet": "eot", "om": "o m", "op": "o p",
        "um": "u m", "up": "u p"}  # fmt: skip
# The names of the letters, as people say them in Hong Kong: T恤 is ti1 seot1.
_LETTERS = {
    "a": "ei1", "b": "bi1", "c": "si1", "d": "di1", "e": "ji1", "f": "e1 fu4", "g": "zi1",
    "h": "ik1 cyu4", "i": "aai1", "j": "zei1", "k": "kei1", "l": "e1 lou4", "m": "em1", "n": "en1",
    "o": "ou1", "p": "pi1", "q": "kiu1", "r": "aa1", "s": "e1 si4", "t": "ti1", "u": "ju1",
    "v": "wi1", "w": "dap6 bi1 ju1", "x": "ik1 si4", "y": "waai1", "z": "ji6 set1",
}  # fmt: skip


class CantoneseSounds:
    """The voice gets these sounds, never the characters, so there is nothing for it to guess."""

    EDGE = Sound(("_",), (_NO_TONE,))  # it was taught to hear one before and after each sentence

    @staticmethod
    def of(spoken: str) -> Sound | None:
        """For jyutping, a letter or a pause. A few characters have two syllables: 卅 is saa1 aa6."""
        if spoken in _PAUSES:
            return Sound((_PAUSES[spoken],), (_NO_TONE,))
        names, tones = [], []
        for syllable in _LETTERS.get(spoken, spoken).split():
            if not re.fullmatch("[a-z]+[1-6]", syllable):
                return None
            parts = _split(syllable[:-1])
            names += parts
            tones += [_NO_TONE + int(syllable[-1])] * len(parts)
        if not names or any(name not in NUMBERS for name in names):
            return None
        return Sound(tuple(names), tuple(tones))


def _split(syllable: str) -> list[str]:
    initial = "" if syllable == "ng" else _INITIAL.match(syllable)[0]
    final = syllable[len(initial) :]
    return [initial, *_ODD.get(final, final).split()]
