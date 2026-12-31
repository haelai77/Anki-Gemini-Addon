"""A voice that can be downloaded."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from .sound import Sound


@dataclass(frozen=True)
class Download:
    """A file that never changes: anything with another checksum is thrown away."""

    url: str
    size: int
    sha256: str
    copy: str = ""  # the address of the same file elsewhere, for when the first one fails


@dataclass(frozen=True, eq=False)
class Voice:
    """Where it comes from, and how to use it."""

    about: str  # the page of its makers
    model: Download
    file: str  # what the model is called on your computer
    lengths: bytes  # the result that says how long each sound lasts
    numbers: Mapping[str, int]  # the number of each sound
    speaker: int
    speed: float  # what 1 means: some voices talk a little fast for a learner
    variety: float  # how much the sound differs from one time to the next
    rhythm_variety: float
    addition: bytes = b""  # what to put at the end of the model
    edge: Sound | None = None  # what it wants before and after each sentence
