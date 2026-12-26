"""How the MeloTTS voice writes the sounds of Mandarin."""

from __future__ import annotations

import re
from dataclasses import dataclass

# The sounds the voice knows. It wants their numbers, counted from 0.
_ALL = (
    "_ AA E EE En N OO V a a: aa ae ah ai an ang ao aw ay b by c ch d dh dy e e: eh ei en eng er "
    "ey f g gy h hh hy i i0 i: ia ian iang iao ie ih in ing iong ir iu iy j jh k ky l m my n ng "
    "ny o o: ong ou ow oy p py q r ry s sh t th ts ty u u: ua uai uan uang uh ui un uo uw v van "
    "ve vn w x y z zh zy ! ? … , . ' -"
).split()
_NUMBERS = {sound: number for number, sound in enumerate(_ALL)}
_PAUSES = {"，": ",", "。": ".", "！": "!", "？": "?"}
# The names of the letters, for T恤. The numbers are how strongly each sound is said.
_LETTERS = {
    "a": "ey 9", "b": "b iy 7 9", "c": "s iy 7 9", "d": "d iy 7 9", "e": "iy 9", "f": "eh f 9 7",
    "g": "jh iy 7 9", "h": "ey ch 9 7", "i": "ay 9", "j": "jh ey 7 9", "k": "k ey 7 9",
    "l": "eh l 9 7", "m": "eh m 9 7", "n": "eh n 9 7", "o": "ow 9", "p": "p iy 7 9",
    "q": "k y uw 7 7 9", "r": "aa r 9 7", "s": "eh s 9 7", "t": "t iy 7 9", "u": "y uw 7 9",
    "v": "v iy 7 9", "w": "d ah b ah l y uw 7 9 7 8 7 7 8", "x": "eh k s 9 7 7", "y": "w ay 7 9",
    "z": "z iy 7 9",
}  # fmt: skip
_INITIAL = re.compile("zh|ch|sh|[bpmfdtnlgkhjqxrzcsyw]?")
_STANDS_ALONE = {"a": "AA", "e": "EE", "o": "OO"}  # said before a vowel that starts a syllable
_ODD = {"m": "EE en", "n": "EE en", "ng": "EE en", "hm": "h en", "hng": "h eng", "r": "EE er",
        "ê": "EE ei"}  # fmt: skip
_AFTER_Y = {"u": "v", "uan": "van", "ue": "ve", "un": "vn", "an": "En", "e": "E"}


@dataclass(frozen=True)
class Sound:
    """What is said for one character, or a pause."""

    names: tuple[str, ...]
    tones: tuple[int, ...]

    @property
    def numbers(self) -> list[int]:
        return [_NUMBERS[name] for name in self.names]


class MeloSounds:
    """The voice gets these sounds, never the characters, so there is nothing for it to guess."""

    @staticmethod
    def of(spoken: str) -> Sound | None:
        """For a syllable with the number of its tone, a letter or a pause."""
        if spoken in _PAUSES:
            return Sound((_PAUSES[spoken],), (0,))
        if spoken in _LETTERS:
            parts = _LETTERS[spoken].split()
            half = len(parts) // 2
            return Sound(tuple(parts[:half]), tuple(map(int, parts[half:])))
        if not re.fullmatch(r"[a-zêü]+[1-5]", spoken):
            return None
        syllable, tone = spoken[:-1], int(spoken[-1])
        names = tuple(_ODD[syllable].split()) if syllable in _ODD else _split(syllable)
        if any(name not in _NUMBERS for name in names):
            return None
        return Sound(names, (tone,) * len(names))


def _split(syllable: str) -> tuple[str, ...]:
    initial = _INITIAL.match(syllable)[0]
    final = syllable[len(initial) :].replace("ü", "v")
    if not final:
        return (syllable,)
    if not initial:
        return _STANDS_ALONE.get(final[0], ""), final
    if initial in ("j", "q", "x", "y"):
        if initial == "y" or final[0] == "u":
            final = _AFTER_Y.get(final, final)
    elif final == "i" and initial in ("zh", "ch", "sh", "r"):
        final = "ir"
    elif final == "i" and initial in ("z", "c", "s"):
        final = "i0"
    return initial, final
