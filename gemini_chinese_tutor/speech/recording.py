"""A sentence that was said."""

from __future__ import annotations

import io
import wave
from array import array
from collections.abc import Sequence

RATE = 44100
_LOUDEST = 28000  # every sentence is as loud as the next
_BARS = 24  # for each character: enough for a short text drawn wide


class Recording:
    """Its sound, and when each part of it starts, in seconds."""

    def __init__(self, samples: Sequence[float], starts: list[float]) -> None:
        level = _LOUDEST / (max(max(samples), -min(samples)) or 1)
        self._samples = array("h", [int(sample * level) for sample in samples])
        self.starts = starts

    @property
    def wav(self) -> bytes:
        file = io.BytesIO()
        with wave.open(file, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(RATE)
            wav.writeframes(self._samples.tobytes())
        return file.getvalue()

    def shape(self, places: Sequence[int]) -> list[list[int]]:
        """How loud it is from each of these parts to the next, from 0 to 99, to draw it."""
        edges = [int(self.starts[place] * RATE) for place in places] + [len(self._samples)]
        return [self._loudness(start, end) for start, end in zip(edges, edges[1:])]

    def _loudness(self, start: int, end: int) -> list[int]:
        cuts = [start + (end - start) * i // _BARS for i in range(_BARS + 1)]
        pieces = [self._samples[a:b] or (0,) for a, b in zip(cuts, cuts[1:])]
        return [99 * max(max(piece), -min(piece)) // _LOUDEST for piece in pieces]
