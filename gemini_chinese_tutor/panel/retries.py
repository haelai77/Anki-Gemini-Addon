"""Sends a request again when Google's limit per minute is over, if you asked for that."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import TYPE_CHECKING

from aqt.qt import QTimer

from ..practice.practice_session import PracticeSession

if TYPE_CHECKING:
    from .tutor_panel import TutorPanel

EXTRA = 0.5  # seconds, because Qt's timers can be a little early


@dataclass
class Retry:
    """One request that is waiting. ``session`` is what you were doing when you asked."""

    session: PracticeSession
    error: dict
    timer: QTimer

    def belongs_to(self, session: PracticeSession) -> bool:
        """A new text is for the card; a check is for one of its texts."""
        if self.error["where"] == "create":
            return (self.session.note_id, self.session.word) == (session.note_id, session.word)
        return self.session.passage is session.passage


class Retries:
    """Each request is sent once more, also if you are on another card by then."""

    def __init__(self, panel: TutorPanel) -> None:
        self._panel = panel
        self._waiting: list[Retry] = []

    def start(self) -> None:
        """Send what was just refused again, once there is room for it."""
        session = self._panel.session
        error = session.error
        if not error or error["fix"] != "minute" or error["waiting"]:
            return
        self.cancel(session)
        timer = QTimer(self._panel.dock)
        timer.setSingleShot(True)
        retry = Retry(session, error, timer)
        timer.timeout.connect(lambda: self._send(retry))
        error["waiting"] = True
        self._waiting.append(retry)
        timer.start(int((max(error["until"] - time.time(), 0) + EXTRA) * 1000))

    def cancel(self, session: PracticeSession) -> None:
        for retry in [retry for retry in self._waiting if retry.belongs_to(session)]:
            self._forget(retry)

    def cancel_all(self) -> None:
        for retry in list(self._waiting):
            self._forget(retry)

    def error_for(self, session: PracticeSession) -> dict | None:
        """The message to show again when you come back to a card that has one waiting."""
        return next((retry.error for retry in self._waiting if retry.belongs_to(session)), None)

    def _forget(self, retry: Retry) -> None:
        retry.timer.stop()
        retry.timer.deleteLater()
        retry.error["waiting"] = False
        self._waiting.remove(retry)

    def _send(self, retry: Retry) -> None:
        panel, session = self._panel, retry.session
        self._forget(retry)
        if retry.belongs_to(panel.session):
            panel.session.error = None
        if retry.error["where"] == "create":
            panel.passage_writer.write_again(session)
        elif answer := session.passage["work"]["answer"].strip():  # you may have changed it since
            panel.answer_checker.check(session.passage, answer)
        panel.render()
