"""Carries out what you click in the panel."""

from __future__ import annotations

import json
import threading
from collections.abc import Callable
from typing import TYPE_CHECKING

from aqt import mw
from aqt.utils import openLink, tooltip

from ..gemini.gemini_client import GeminiClient
from ..gemini.gemini_error import GeminiError
from ..gemini.prompts import DIFFICULTIES
from ..practice.answer_comparer import AnswerComparer
from ..practice.feedback import Feedback

if TYPE_CHECKING:
    from .tutor_panel import TutorPanel

# What the settings page may change, besides the difficulty.
SETTINGS = (
    "hsk_level",
    "sentences",
    "show_pinyin",
    "write_ahead",
    "cantonese",
    "southern",
    "new_words_deck",
)


class PanelCommands:
    """The page sends "gct:name:value", with the value as JSON, and ``_on_name`` carries it out."""

    def __init__(self, panel: TutorPanel) -> None:
        self._panel = panel
        self._settings = panel.settings

    def handle(self, message: str):
        """Called by Anki for every message of the page. What it returns goes back to the page."""
        if not message.startswith("gct:"):
            return None
        _, name, value = message.split(":", 2)
        return getattr(self, f"_on_{name}")(json.loads(value))

    # --- words -------------------------------------------------------------------

    def _on_look(self, value: dict) -> dict | None:
        panel = self._panel
        if value.get("cantonese"):
            return panel.cantonese_version.look_up(str(value["text"]), int(value["index"]))
        # The readings only count where the text has the same phrase.
        return panel.look_up(value, panel.session.readings)

    def _on_add(self, value: list) -> None:
        """Add a card for a new word."""
        panel, passage = self._panel, self._panel.session.passage
        word, pinyin = value
        panel.new_word_list.forget_cards()
        # The card says what the panel says.
        shown = panel.new_word_list.find_reading(passage, panel.vocabulary_here, word, pinyin)
        if not shown or shown["mine"] or shown["added"]:
            panel.render()
            return
        note = panel.new_word_cards.new_note(word, shown, passage)
        deck_id = panel.new_word_cards.chosen_deck_id()

        def done(_) -> None:
            panel.keep_answer()  # again: a word added just before may have used up the first one
            panel.new_word_list.forget_cards()
            passage.setdefault("added", []).append(f"{word} {pinyin}")
            panel.passage_store.save()
            panel.render()

        panel.keep_answer()
        panel.new_word_cards.add(note, deck_id, done)

    def _on_front(self, value: list) -> None:
        """Move the card you have for a word to the front of its deck's new cards."""
        panel = self._panel
        word, pinyin = value
        panel.new_word_list.forget_cards()
        shown = panel.new_word_list.find_reading(
            panel.session.passage, panel.vocabulary_here, word, pinyin
        )
        if not shown or not shown["mine"] or shown["mine"]["state"] != "new":
            return

        def done(_) -> None:
            panel.keep_answer()
            panel.new_word_list.forget_cards()
            panel.render()
            tooltip("Moved to the front of that deck's new cards. Ctrl+Z undoes it.")

        panel.keep_answer()
        panel.new_word_cards.move_to_front(shown["mine"]["cards"], done)

    # --- practising --------------------------------------------------------------

    def _on_create(self, _) -> None:
        self._panel.passage_writer.create()

    def _on_reveal(self, _) -> None:
        self._panel.session.revealed = True
        self._panel.cantonese_version.add_if_missing()
        self._panel.render()

    def _on_cantonese(self, _) -> None:
        """Try again to add the Cantonese version."""
        self._panel.cantonese_version.add_if_missing()
        self._panel.render()

    def _on_check(self, answer: str) -> None:
        panel, passage = self._panel, self._panel.session.passage
        if not passage or not answer or panel.work:
            return
        hsk, mandarin = panel.learner.hsk, panel.mandarin
        southern = bool(self._settings.get("southern"))
        if AnswerComparer.same_sentence(answer, mandarin.cleaner.clean(passage["chinese"])):
            # The model answer itself: no need to spend a request on it.
            panel.session.error = None
            panel.session.feedback = Feedback(answer, {"verdict": "correct"}, passage, mandarin)
            panel.cantonese_version.add_if_missing()
            panel.render()
            panel.web.eval("gct.showVerdict()")
            return

        def check() -> dict:
            return panel.tutor.check_answer(
                passage["english"], passage["chinese"], answer, hsk, southern
            )

        def done(reply: dict) -> None:
            panel.session.feedback = Feedback(answer, reply, passage, mandarin)
            panel.cantonese_version.add_if_missing()

        self._wait_for("check", check, done, after="gct.showVerdict()")

    # --- which word to practise --------------------------------------------------

    def _on_fields(self, choice: list) -> None:
        """[word, meaning]: field names, or None for automatic; no meaning is ""."""
        panel = self._panel
        if panel.locked or not mw.reviewer.card:
            return
        note = mw.reviewer.card.note()
        if len(choice) != 2 or any(name not in (None, "", *note.keys()) for name in choice):
            return
        panel.note_type_fields.choose(note, choice)
        panel.fields_changed()

    def _on_stop(self, stop: bool) -> None:
        """Stop practising this type of card, or start again."""
        panel = self._panel
        if panel.locked or not mw.reviewer.card:
            return
        panel.note_type_fields.switch_off(mw.reviewer.card.note().mid, stop)
        panel.fields_changed()

    # --- settings ----------------------------------------------------------------

    def _on_set(self, value: list) -> None:
        panel = self._panel
        name, setting = value
        if name == "difficulty" and setting in DIFFICULTIES:
            panel.difficulty = setting
        elif name not in SETTINGS:
            return
        if name == "new_words_deck" and setting not in panel.new_word_cards.decks():
            return
        if name == "hsk_level":
            self._settings.put("hsk_auto", not setting)  # 0 means automatic
        if name != "hsk_level" or setting:
            self._settings.put(name, setting)
        if name == "write_ahead" and setting:
            panel.passage_writer.start_now()
        if name == "cantonese":
            threading.Thread(target=panel.cantonese.load, daemon=True).start()
            panel.cantonese_version.add_if_missing()
        panel.render()

    def _on_models(self, choice: list) -> None:
        self._settings.put("model_order", choice)
        self._panel.render()

    def _on_studio(self, page: str) -> None:
        openLink("https://aistudio.google.com/" + ("rate-limit" if page == "limits" else "apikey"))

    def _on_editkey(self, editing: bool) -> None:
        session = self._panel.session
        session.editing_key, session.key_error = editing, ""
        self._panel.render()

    def _on_savekey(self, key: str) -> None:
        panel = self._panel
        if panel.work:
            return
        if not key:
            panel.session.key_error = "Paste your key first."
            panel.render()
            return

        def done(_) -> None:
            self._settings.put("api_key", key)
            panel.session.editing_key, panel.session.key_error = False, ""

        self._wait_for("key", GeminiClient(key, []).check_key, done)

    # --- waiting for Google ------------------------------------------------------

    def _wait_for(self, kind: str, work: Callable, done: Callable, after: str = "") -> None:
        """Check a key or an answer. The result is dropped if the card changed meanwhile.

        ``after`` is JavaScript to run once the result is on the page.
        """
        panel = self._panel
        panel.job += 1
        job = panel.job

        def success(result) -> None:
            if job == panel.job:
                panel.session.waiting = ""
                done(result)
                panel.render()
                if after:
                    panel.web.eval(after)

        def failure(error: Exception) -> None:
            if job == panel.job:
                panel.session.waiting = ""
                panel.show_failure(kind, error)
            if not isinstance(error, GeminiError):
                raise error

        session = panel.session
        session.waiting, session.error, session.key_error = kind, None, ""
        panel.render()
        panel.background_tasks.run(work, success, failure)
