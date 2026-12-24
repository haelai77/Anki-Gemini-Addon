"""The translation panel docked beside the card during review."""

from __future__ import annotations

import json
from collections.abc import Callable

from aqt import mw
from aqt.qt import Qt

from ..cantonese.cantonese import Cantonese
from ..collection.field_detector import FieldDetector
from ..collection.field_text_reader import FieldTextReader
from ..collection.learner import Learner
from ..collection.new_word_cards import NewWordCards
from ..collection.note_type_fields import NoteTypeFields
from ..collection.owned_card_finder import OwnedCardFinder
from ..collection.vocabulary import Vocabulary
from ..gemini.gemini_client import GeminiClient
from ..gemini.gemini_error import GeminiError
from ..gemini.model_usage import USAGE_FILE, ModelUsage
from ..gemini.prompts import DIFFICULTIES
from ..gemini.tutor import Tutor
from ..mandarin.mandarin import Mandarin
from ..practice.passage_store import PassageStore
from ..practice.practice_session import PracticeSession
from ..settings.settings import Settings
from .background_tasks import BackgroundTasks
from .cantonese_version import CantoneseVersion
from .new_word_list import NewWordList
from .panel_commands import PanelCommands
from .panel_dock import PanelDock
from .panel_state import PanelState
from .panel_web_view import PanelWebView
from .passage_writer import PassageWriter


class TutorPanel:
    """Follows the reviewer, and holds the parts that do the work."""

    def __init__(
        self, mandarin: Mandarin, cantonese: Cantonese, settings: Settings, on_close: Callable
    ) -> None:
        self.mandarin = mandarin
        self.cantonese = cantonese
        self.settings = settings

        self.session = PracticeSession()
        self.locked = True  # the card's answer is still hidden
        self.reopen_card = 0  # card whose answer Anki is about to hide by refreshing
        self.job = 0  # results of older jobs are ignored
        self.difficulty = self._saved_difficulty()

        self.passage_store = PassageStore()
        api_key = settings.get("api_key") or ""
        self.client = GeminiClient(api_key, [], ModelUsage(USAGE_FILE))
        self.tutor = Tutor(self.client)
        self.background_tasks = BackgroundTasks(self.client, settings)

        reader = FieldTextReader(mandarin.cedict, mandarin.annotator)
        self.note_type_fields = NoteTypeFields(FieldDetector(mandarin.cedict, reader), settings)
        no_words = Vocabulary(mandarin.cedict, mandarin.annotator)
        self.learner = Learner(no_words, settings, self.note_type_fields.fields_for)
        self.new_word_cards = NewWordCards(settings)
        card_finder = OwnedCardFinder(self.note_type_fields.fields_even_if_off)
        self.new_word_list = NewWordList(mandarin, card_finder, self.new_word_cards)

        self.passage_writer = PassageWriter(self)
        self.cantonese_version = CantoneseVersion(self, cantonese, settings)
        self.commands = PanelCommands(self)
        self.state = PanelState(self)
        self._open_window(on_close)
        self.refresh_known()

    def _open_window(self, on_close: Callable) -> None:
        self.dock = PanelDock(on_close)
        self.web = PanelWebView(self.dock, title="translation practice")
        self.web.setMinimumWidth(330)
        self.dock.setWidget(self.web)
        self.web.set_bridge_command(self.commands.handle, self)
        web = self.settings.WEB
        self.web.stdHtml(
            "", css=[f"{web}/panel.css"], js=[f"{web}/hover.js", f"{web}/panel.js"], context=self
        )
        mw.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.dock)
        mw.resizeDocks([self.dock], [430], Qt.Orientation.Horizontal)

    def close(self) -> None:
        self.job += 1
        self.session.note_id = 0  # texts still being written are saved but not shown
        mw.removeDockWidget(self.dock)
        self.web.cleanup()
        self.dock.deleteLater()

    @property
    def work(self) -> str:
        """What this card is waiting for: "create", "check", "key" or nothing."""
        writing = self.passage_writer.is_writing(self.session.note_id)
        return self.session.waiting or ("create" if writing else "")

    @property
    def vocabulary_here(self) -> Vocabulary:
        """The words you know, with the one on this card."""
        return self.learner.vocabulary.with_words({self.session.word})

    # --- following the reviewer --------------------------------------------------

    def show_card(self, card, locked: bool) -> None:
        """Anki shows a card's question (``locked``) or its answer."""
        note = card.note()
        self.locked = locked
        if note.id != self.session.note_id:
            self.job += 1
            self._start_session(note.id, *self.note_type_fields.read(note))
        if self.settings.get("write_ahead") and self.settings.get("api_key"):
            self.passage_writer.write_ahead(card)
        self.render()

    def _start_session(self, note_id: int, word: str, meaning: str) -> None:
        """Open the last text saved for the note, if there is one."""
        saved = self.passage_store.for_word(note_id, word)
        self.session = PracticeSession(note_id, word, meaning, saved[-1] if saved else None)

    def open_passage(self, passage: dict) -> None:
        self.session = self.session.with_passage(passage)

    def keep_answer(self) -> None:
        """Anki hides the answer after a change to your cards: show it again."""
        card = mw.reviewer.card
        if card and card.nid == self.session.note_id and not self.locked:
            self.reopen_card = card.id

    # --- following your settings -------------------------------------------------

    def _saved_difficulty(self) -> str:
        difficulty = self.settings.get("difficulty")
        return difficulty if difficulty in DIFFICULTIES else "known"

    def config_edited(self) -> None:
        """Other fields or another search change which words count as studied."""
        self.difficulty = self._saved_difficulty()
        self.fields_changed()

    def fields_changed(self) -> None:
        """Read the card again. If it has another word now, open the text for that word."""
        self.refresh_known()
        card = mw.reviewer.card
        if card and card.nid == self.session.note_id:
            word, self.session.meaning = self.note_type_fields.read(card.note())
            if word != self.session.word:
                self.job += 1
                self.passage_writer.forget_prepared()
                self._start_session(card.nid, word, self.session.meaning)
        self.render()

    def refresh_known(self) -> None:
        """Look through your collection again for the words you have studied."""
        self.note_type_fields.refresh()
        self.new_word_list.forget_cards()
        self.learner.refresh()

    # --- what the page shows -----------------------------------------------------

    def look_up(self, value: dict, readings=()) -> dict | None:
        """Describe the word at ``value["index"]`` in ``value["text"]`` for the popup."""
        lookup = self.mandarin.lookup
        info = lookup.look_up(str(value["text"]), int(value["index"]), readings)
        if info:
            info["known"] = not self.learner.vocabulary.new_words(info["word"])
        return info

    def show_failure(self, kind: str, error: Exception) -> None:
        """Say what went wrong with a "create", "check" or "key"."""
        expected = isinstance(error, GeminiError)
        text = str(error) if expected else "Something unexpected went wrong."
        if kind == "key":
            self.session.key_error = text
            self.render()
            return
        fix = error.kind if expected else ""
        if fix == "daily":
            text += (
                " You can still compare with the model answer."
                if kind == "check"
                else " Try again tomorrow."
            )
        action = "check your answer" if kind == "check" else "write a text"
        title = f"Couldn't {action}."
        self.session.error = {"where": kind, "title": title, "text": text, "fix": fix}
        self.render()

    def render(self) -> None:
        self.web.eval(f"gct.render({json.dumps(self.state.to_page())});")
