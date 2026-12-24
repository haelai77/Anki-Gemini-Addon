"""What you are doing with the card on screen."""

from __future__ import annotations

from dataclasses import dataclass

from .feedback import Feedback


@dataclass
class PracticeSession:
    """One text and your work on it. Another card or another text starts a new session."""

    note_id: int = 0
    word: str = ""  # empty if the card has no word to practise
    meaning: str = ""
    passage: dict | None = None  # the text, as ``Tutor.write_passage`` gives it
    feedback: Feedback | None = None
    error: dict | None = None  # what went wrong, for the page to draw
    revealed: bool = False  # you clicked to see the model answer
    waiting: str = ""  # "check" or "key" while waiting for Google
    editing_key: bool = False
    key_error: str = ""
    cantonese_error: str = ""

    def with_passage(self, passage: dict | None) -> PracticeSession:
        """A new session for the same word."""
        return PracticeSession(self.note_id, self.word, self.meaning, passage)

    @property
    def shows_model_answer(self) -> bool:
        return bool(self.passage) and (self.revealed or bool(self.feedback))

    @property
    def readings(self) -> list:
        """The readings Gemini chose for the text."""
        return (self.passage or {}).get("readings", [])
