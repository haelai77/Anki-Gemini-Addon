"""What the voice says for one character, or a pause."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Sound:
    """Its parts, as the voice names them, and the number of the tone of each."""

    names: tuple[str, ...]
    tones: tuple[int, ...]
