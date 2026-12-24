"""Draws a text with its readings above the characters."""

from __future__ import annotations

import html
import re
from collections.abc import Callable

from .syllable import PIECE, Syllable


class RubyRenderer:
    """Makes HTML with a reading above each character."""

    def __init__(self, read: Callable[[str], list[Syllable]]) -> None:
        """``read`` gives the syllables of a text, as ``PinyinAnnotator.annotate`` does."""
        self._read = read

    def render(
        self, text: str, dropped: dict[int, str] | None = None, **marks: list[tuple[int, int]]
    ) -> str:
        """The text as HTML.

        Guessed readings get class "unsure". ``marks`` maps a class name to the (start, end)
        spans that should have it: ``render(text, new=[(0, 2)])``. ``dropped`` maps a place in
        the text to characters to show there crossed out; they don't affect the readings.
        """
        parts = []
        # Each character gets its own line through it: one long line would miss most of them.
        crossed_out = {
            place: "".join(f"<del>{html.escape(piece)}</del>" for piece in PIECE.findall(gone))
            for place, gone in (dropped or {}).items()
        }
        marked = {
            name: {place for start, end in spans for place in range(start, end)}
            for name, spans in marks.items()
        }
        for place, syllable in enumerate(self._read(text)):
            parts.append(crossed_out.get(place, ""))
            if not syllable.pinyin:
                parts.append(html.escape(syllable.char).replace("\n", "<br>"))
                continue
            classes = [name for name, places in marked.items() if place in places]
            if not syllable.sure:
                classes.append("unsure")
            attributes = f' class="{" ".join(classes)}"' if classes else ""
            reading = html.escape(syllable.pinyin)
            parts.append(f"<ruby{attributes}>{syllable.char}<rt>{reading}</rt></ruby>")
        parts.append(crossed_out.get(len(text), ""))
        # Keep closing punctuation on the same line as the character before it.
        return re.sub(
            r"(<ruby[^>]*>(?:(?!</ruby>).)*</ruby>[，。！？；：、”’）》…]+)",
            r'<span class="keep">\1</span>',
            "".join(parts),
        )
