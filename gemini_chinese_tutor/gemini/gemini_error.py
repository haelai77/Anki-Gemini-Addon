"""What went wrong with a request, in words that can be shown to you."""

from __future__ import annotations


class GeminiError(Exception):
    """Message is safe to show to the user.

    kind: "key" (needs changing), "daily" (used up) or "minute" (too many at once: there is
    room again in ``wait`` seconds).
    """

    def __init__(self, message: str, kind: str = "", wait: float = 0) -> None:
        super().__init__(message)
        self.kind = kind
        self.wait = wait
