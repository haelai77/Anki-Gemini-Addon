"""What went wrong with a request, in words that can be shown to you."""

from __future__ import annotations


class GeminiError(Exception):
    """Message is safe to show to the user. kind: "key" (needs changing) or "daily" (used up)."""

    def __init__(self, message: str, kind: str = "") -> None:
        super().__init__(message)
        self.kind = kind
