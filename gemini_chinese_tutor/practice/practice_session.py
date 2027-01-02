"""What you are doing with the card on screen."""

from __future__ import annotations

from dataclasses import dataclass

from ..cantonese.cantonese import Cantonese
from ..mandarin.mandarin import Mandarin
from .feedback import Feedback


@dataclass
class PracticeSession:
    """One text and your work on it. Another card or another text starts a new session."""

    note_id: int = 0
    word: str = ""  # empty if the card has no word to practise
    meaning: str = ""
    passage: dict | None = None  # the text, as ``Tutor.write_passage`` gives it
    answer: str = ""  # what is in the answer box
    feedback: Feedback | None = None
    error: dict | None = None  # what went wrong, for the page to draw
    revealed: bool = False  # you clicked to see the model answer
    hints: int = 0  # how many you asked for; not kept, because asking again costs nothing
    has_earlier: bool = False  # the text has an earlier answer of yours, not shown yet
    checking_key: bool = False
    editing_key: bool = False
    key_error: str = ""
    cantonese_error: str = ""

    def with_passage(self, passage: dict | None) -> PracticeSession:
        """A new session for the same word."""
        return PracticeSession(self.note_id, self.word, self.meaning, passage)

    # --- your work is saved with the text ----------------------------------------

    def keep(self, today: int) -> None:
        """Note what you have done, in the text itself. An earlier answer stays until you type
        a new one or have it shown."""
        if not self.passage or self.has_earlier:
            return
        self.passage["work"] = {
            "day": today,
            "answer": self.answer,
            "revealed": self.revealed,
        }
        if self.feedback:
            self.passage["work"]["checked"] = self.feedback.answer
            self.passage["work"]["reply"] = self.feedback.reply

    def resume(
        self, today: int, mandarin: Mandarin, cantonese: Cantonese, is_waiting: bool = False
    ) -> None:
        """Go on where you left off today. If you had finished, or on another day, practise the
        text afresh. ``is_waiting``: your answer is still to be marked."""
        work = (self.passage or {}).get("work")
        if not work:
            return
        if is_waiting or (work["day"] == today and not _is_finished(work)):
            self.show_work(mandarin, cantonese)
        else:
            self.has_earlier = bool(work["answer"])

    def afresh(self) -> PracticeSession:
        """The same text with nothing done yet. What was kept can still be shown."""
        session = self.with_passage(self.passage)
        session.has_earlier = bool(self.passage.get("work", {}).get("answer"))
        return session

    def show_work(self, mandarin: Mandarin, cantonese: Cantonese) -> None:
        """Bring back what was kept, whenever that was."""
        work = self.passage["work"]
        work.pop("unseen", None)
        self.has_earlier = False
        self.answer, self.revealed = work["answer"], work["revealed"]
        if "reply" in work:
            self.feedback = Feedback(
                work["checked"], work["reply"], self.passage, mandarin, cantonese
            )

    @property
    def is_started(self) -> bool:
        """You are working on the text, not only passing it."""
        return bool(self.passage) and bool(self.answer or self.hints or self.shows_model_answer)

    @property
    def is_unfinished(self) -> bool:
        """You have typed something, and not had it marked or seen the model answer since."""
        if not self.passage or not self.answer.strip():
            return False
        if self.feedback:
            return self.answer.strip() != self.feedback.answer.strip()
        return not self.revealed

    @property
    def progress(self) -> tuple:
        """Changes when you do something with the text."""
        return self.answer, self.revealed, self.hints, self.feedback

    @property
    def shows_model_answer(self) -> bool:
        return bool(self.passage) and (self.revealed or bool(self.feedback))

    @property
    def readings(self) -> list:
        """The readings Gemini chose for the text."""
        return (self.passage or {}).get("readings", [])


def is_waiting_for_you(passage: dict, today: int) -> bool:
    """You typed an answer today that is not finished, so the text should still be there."""
    work = passage.get("work")
    return bool(work and work["answer"].strip()) and work["day"] == today and not _is_finished(work)


def _is_finished(work: dict) -> bool:
    """You have seen the marks or the model answer, and not changed your answer since."""
    if work.get("unseen"):  # marked while you were on another card
        return False
    if "reply" in work:
        return work["answer"].strip() == work["checked"].strip()
    return work["revealed"]
