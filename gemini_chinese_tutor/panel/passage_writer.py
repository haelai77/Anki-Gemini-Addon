"""Has texts written: when you ask for one, and ahead of time for this card and the next."""

from __future__ import annotations

from typing import TYPE_CHECKING

from aqt import mw
from aqt.qt import QTimer

from ..collection.vocabulary import Vocabulary
from ..gemini.gemini_error import GeminiError
from ..gemini.prompts import SOUTHERN_WORDS
from ..mandarin.er_ending import ErEnding
from ..practice.practice_session import PracticeSession
from ..practice.review_pace import QUICK_SECONDS, ReviewPace

if TYPE_CHECKING:
    from .tutor_panel import TutorPanel

MOST_AT_ONCE = 3  # texts being written, before the next card has to wait its turn


class PassageWriter:
    """Writes in the background. A text is saved even if you have moved on by then."""

    def __init__(self, panel: TutorPanel) -> None:
        self._panel = panel
        self._being_written: set[int] = set()  # notes that a text is being written for
        self._prepared = 0  # the last note written ahead, so a failure is not repeated
        self._pace = ReviewPace()

    def is_writing(self, note_id: int) -> bool:
        return note_id in self._being_written

    def forget_prepared(self) -> None:
        self._prepared = 0

    @property
    def is_on(self) -> bool:
        """Whether you want texts in advance, and there is a key to write them with."""
        settings = self._panel.settings
        return bool(settings.get("write_ahead") and settings.get("api_key"))

    @property
    def is_paused(self) -> bool:
        """You are going through your cards quickly, so texts in advance would be wasted."""
        return self.is_on and self._pace.is_quick

    def create(self) -> None:
        """Write a text for this card because you asked for one."""
        panel, session = self._panel, self._panel.session
        if panel.work or not session.word or panel.locked:
            return
        panel.refresh_known()
        session.error = None
        panel.retries.cancel(session)
        self._pace.slow_down()
        self._write(session.note_id, session.word, session.meaning, focus=True)
        panel.render()
        panel.web.setFocus()

    def write_again(self, session: PracticeSession) -> None:
        """Write a text that was refused before, perhaps for a card you have left."""
        if not self.is_writing(session.note_id):
            self._write(session.note_id, session.word, session.meaning)

    def start_now(self) -> None:
        """You switched texts in advance on: begin with the card on screen."""
        card = mw.reviewer.card
        self._pace.slow_down()
        if card and card.nid == self._panel.session.note_id:
            self.write_ahead(card)

    def replace(self) -> None:
        """You want another number of sentences: write this card's text again."""
        panel, session, card = self._panel, self._panel.session, mw.reviewer.card
        if self.is_on and card and card.nid == session.note_id:
            session.error = None
            panel.retries.cancel(session)
            self._pace.slow_down()
            self._write(session.note_id, session.word, session.meaning, ahead=True)

    def next_card(self) -> None:
        """Another card is shown. While paused, wait to see whether you stay on it."""
        self._pace.next_card()
        if self.is_paused:
            # A second extra, because Qt's timers can be a little early.
            QTimer.singleShot((QUICK_SECONDS + 1) * 1000, self._resume)

    def _resume(self) -> None:
        """Write again if you are still on the card that the timer was started for."""
        panel, card = self._panel, mw.reviewer.card
        if not (self.is_paused and self._pace.has_stayed):
            return
        if mw.state == "review" and card and card.nid == panel.session.note_id:
            if panel.dock.isVisible():
                self._pace.slow_down()
                self.write_ahead(card)
                panel.render()

    def write_ahead(self, card) -> None:
        """Write this card's text, if it has none of the right length, and the next card's.

        Started on the question side, so it is often ready with the answer. Until then
        the panel shows only a note. After an error it waits for "Try again".
        """
        if not self.is_on or self.is_paused:
            return
        panel, session = self._panel, self._panel.session
        is_busy = session.is_started or panel.work or session.error
        if session.word and not (is_busy or panel.has_text(session.note_id, session.word)):
            self._write(session.note_id, session.word, session.meaning, ahead=True)
        self._prepare_next(card)

    def _prepare_next(self, card) -> None:
        """Write the next card's text while you are still on this one."""
        for queued in mw.col.sched.get_queued_cards(fetch_limit=3).cards:
            note_id = queued.card.note_id
            if note_id == card.nid:
                continue  # this card, or another card of the same word
            if note_id == self._prepared or self.is_writing(note_id):
                return
            word, meaning = self._panel.note_type_fields.read(mw.col.get_note(note_id))
            has_text = self._panel.has_text(note_id, word)
            if has_text or len(self._being_written) >= MOST_AT_ONCE:
                return
            if word:
                self._prepared = note_id
                self._write(note_id, word, meaning, ahead=True)
            return

    def _write(
        self, note_id: int, word: str, meaning: str, *, focus: bool = False, ahead: bool = False
    ) -> None:
        """``focus``: put the cursor in the answer box when it is ready."""
        panel = self._panel
        # Scanning the collection takes a moment: don't hold up every card for it.
        if panel.learner.is_out_of_date:
            panel.refresh_known()
        work = self._prepare_request(note_id, word, meaning, ahead)
        progress = panel.session.progress

        def success(passage: dict) -> None:
            self._being_written.discard(note_id)
            panel.passage_store.add(note_id, {**passage, "word": word})
            session = panel.session
            if note_id != session.note_id:
                return
            began = ahead and session.is_started and session.progress != progress
            if word != session.word or began:
                # You chose another field, or began with the text before. Find it under "Next text".
                panel.render()
            else:
                panel.open_passage(panel.passage_store.all_for(note_id)[-1])
                panel.session.editing_key = session.editing_key
                if passage["sentences"] != panel.settings.get("sentences"):
                    panel.sentences_changed()  # you chose another number meanwhile
                panel.render()
                if focus and not panel.locked:
                    panel.web.eval("gct.focusAnswer()")

        def failure(error: Exception) -> None:
            self._being_written.discard(note_id)
            if note_id == panel.session.note_id:
                panel.show_failure("create", error)
            if not isinstance(error, GeminiError):
                raise error

        self._being_written.add(note_id)
        panel.background_tasks.run(work, success, failure)

    def _prepare_request(self, note_id: int, word: str, meaning: str, ahead: bool):
        """What to do in the background, with everything it needs read from Anki beforehand."""
        panel = self._panel
        settings, tutor, cleaner = panel.settings, panel.tutor, panel.cantonese.cleaner
        difficulty, hsk, sentences = panel.difficulty, panel.learner.hsk, settings.get("sentences")
        vocabulary: Vocabulary = panel.learner.vocabulary
        avoid = [passage["english"] for passage in panel.passage_store.for_word(note_id, word)]
        cantonese, southern = settings.cantonese_on, bool(settings.get("southern"))
        allowed = {word}
        if southern:  # knowing 西红柿 is enough for a text with 番茄
            allowed |= {
                south for south, north in SOUTHERN_WORDS.items() if vocabulary.is_known(north)
            }

        def write(rejected=()) -> dict:
            passage = tutor.write_passage(
                word,
                meaning,
                sorted(vocabulary.words),
                difficulty,
                hsk,
                sentences,
                avoid,
                rejected,
                ahead,
                cantonese,
                southern,
            )
            if southern:  # Gemini often forgets
                ErEnding.remove_from(passage, word)
            passage["sentences"] = sentences
            if "cantonese" in passage:
                passage["cantonese"] = cleaner.clean(passage["cantonese"])
            return passage

        def unknown_words(passage: dict) -> list[str]:
            return vocabulary.with_words(allowed).new_words(passage["chinese"])

        def work() -> dict:
            passage = write()
            if difficulty == "known" and (rejected := unknown_words(passage)):
                try:
                    second = write(rejected)
                except GeminiError:
                    return passage  # still usable: the new words are marked
                if len(unknown_words(second)) < len(rejected):
                    return second
            return passage

        return work
