"""The translation panel docked beside the card during review."""

from __future__ import annotations

import json
import time
from collections.abc import Callable

from aqt import mw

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
from ..mandarin.er_ending import ErEnding
from ..mandarin.mandarin import Mandarin
from ..practice.passage_store import PassageStore
from ..practice.practice_session import PracticeSession, is_waiting_for_you
from ..settings.settings import Settings
from .answer_checker import AnswerChecker
from .background_tasks import BackgroundTasks
from .cantonese_version import CantoneseVersion
from .model_adder import ModelAdder
from .new_word_list import NewWordList
from .panel_commands import PanelCommands
from .panel_dock import PanelDock
from .panel_shortcut import PanelShortcut
from .panel_state import PanelState
from .panel_web_view import PanelWebView
from .passage_writer import PassageWriter
from .read_aloud import ReadAloud
from .retries import Retries
from .update_check import UpdateCheck


class TutorPanel:
    """Follows the reviewer, and holds the parts that do the work."""

    def __init__(
        self,
        mandarin: Mandarin,
        cantonese: Cantonese,
        settings: Settings,
        shortcut: PanelShortcut,
        on_close: Callable,
    ) -> None:
        self.mandarin = mandarin
        self.cantonese = cantonese
        self.settings = settings
        self.shortcut = shortcut

        self.session = PracticeSession()
        self.locked = True  # the card's answer is still hidden
        self.is_closed = False
        self.reopen_card = 0  # card whose answer Anki is about to hide by refreshing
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
        self.answer_checker = AnswerChecker(self)
        self.retries = Retries(self)
        self.cantonese_version = CantoneseVersion(self, cantonese, settings)
        self.read_aloud = ReadAloud(self)
        self.update_check = UpdateCheck(self._render_if_open)
        self.model_adder = ModelAdder(
            self.client, self.background_tasks, settings, self._render_if_open
        )
        self.commands = PanelCommands(self)
        self.state = PanelState(self)
        self._open_window(on_close)
        self.refresh_known()

    def _open_window(self, on_close: Callable) -> None:
        self.dock = PanelDock(self.settings, on_close, on_moved=self._render_if_open)
        self.web = PanelWebView(self.dock, title="translation practice")
        self.web.setMinimumWidth(330)
        self.dock.setWidget(self.web)
        self.web.set_bridge_command(self.commands.handle, self)
        web = self.settings.WEB
        self.web.stdHtml(
            "", css=[f"{web}/panel.css"], js=[f"{web}/hover.js", f"{web}/panel.js"], context=self
        )

    def close(self) -> None:
        self.is_closed = True
        self.retries.cancel_all()
        self.read_aloud.close()
        self.session = PracticeSession()  # what Gemini still sends is saved but not shown
        self.passage_store.save_if_changed()
        self.dock.remove()
        self.web.cleanup()
        self.dock.deleteLater()

    @property
    def work(self) -> str:
        """What this card is waiting for: "create", "check", "key" or nothing."""
        if self.session.checking_key:
            return "key"
        if self.answer_checker.is_checking(self.session.passage):
            return "check"
        return "create" if self.passage_writer.is_writing(self.session.note_id) else ""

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
            self._start_session(note.id, *self.note_type_fields.read(note))
            self.passage_writer.next_card()
        elif locked and self.session.passage:  # back at the same card, from your decks for example
            self.open_passage(self.session.passage)
            self._prefer_length()
        self.passage_writer.write_ahead(card)
        self.render()

    def _start_session(self, note_id: int, word: str, meaning: str) -> None:
        """Open the last text saved for the note, if there is one. Rather one with as many
        sentences as you want, unless you are in the middle of another."""
        self.passage_store.save_if_changed()  # your work on the card before
        saved = self.passage_store.for_word(note_id, word)
        self.session = PracticeSession(note_id, word, meaning)
        self.open_passage(saved[-1] if saved else None)
        self._prefer_length()

    def _prefer_length(self) -> None:
        if self.session.passage and not self.session.is_started:
            self._open_right_length()

    def _open_right_length(self) -> bool:
        """Show a saved text with as many sentences as you want. False if there is none."""
        saved = self._with_right_length(self.session.note_id, self.session.word)
        if saved and not any(passage is self.session.passage for passage in saved):
            self.open_passage(saved[-1])
        return bool(saved)

    def _with_right_length(self, note_id: int, word: str) -> list[dict]:
        return self.passage_store.with_sentences(note_id, word, self.settings.get("sentences"))

    def has_text(self, note_id: int, word: str) -> bool:
        """Whether the note needs no new text: one has the right length, or has your answer."""
        saved = self.passage_store.for_word(note_id, word)
        if saved and is_waiting_for_you(saved[-1], mw.col.sched.today):
            return True
        return bool(self._with_right_length(note_id, word))

    def open_passage(self, passage: dict | None) -> None:
        """Show a text, with your work on it if you hadn't finished that today."""
        self.use_chosen_words(passage)
        self.session = self.session.with_passage(passage)
        self.session.error = error = self.retries.error_for(self.session)
        is_refused = bool(error) and error["where"] == "check"
        is_waiting = is_refused or self.answer_checker.is_checking(passage)
        self.session.resume(mw.col.sched.today, self.mandarin, self.cantonese, is_waiting)

    def use_chosen_words(self, passage: dict | None) -> None:
        """Bring a text from before you chose southern Mandarin into line."""
        if passage and self.settings.get("southern"):
            if ErEnding.remove_from(passage, passage.get("word", self.session.word)):
                self.passage_store.save_later()

    def keep_work(self) -> None:
        """Call this when you have typed, asked for help or been marked."""
        self.session.keep(mw.col.sched.today)
        self.passage_store.save_later()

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
        self.dock.settings_edited()
        self.fields_changed()

    def sentences_changed(self) -> None:
        """Give this card a text of the new length, unless you are in the middle of one."""
        self.passage_writer.forget_prepared()
        if not self.session.word or self.work or self.session.is_unfinished:
            return
        if not self._open_right_length():
            self.passage_writer.replace()

    def fields_changed(self) -> None:
        """Read the card again. If it has another word now, open the text for that word."""
        self.refresh_known()
        card = mw.reviewer.card
        if card and card.nid == self.session.note_id:
            word, self.session.meaning = self.note_type_fields.read(card.note())
            if word != self.session.word:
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
            text += f" They reset at {ModelUsage.next_reset():%H:%M}."
            if kind == "check":
                text += " You can still compare with the model answer."
        if fix == "minute":
            text = "Rate limited by Google."
        action = "check your answer" if kind == "check" else "write a text"
        title = f"Couldn't {action}."
        self.session.error = {"where": kind, "title": title, "text": text, "fix": fix}
        if fix == "minute":
            self.session.error |= {"until": time.time() + error.wait, "waiting": False}
        self.render()

    def render(self) -> None:
        self.web.eval(f"gct.render({json.dumps(self.state.to_page())});")
        self.read_aloud.prepare()

    def _render_if_open(self) -> None:
        if not self.is_closed:
            self.render()
