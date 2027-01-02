"""Carries out what you click in the panel."""

from __future__ import annotations

import json
import threading
from collections.abc import Callable
from typing import TYPE_CHECKING

from aqt import mw
from aqt.utils import openLink, tooltip

from ..cantonese.cantonese_detector import CantoneseDetector
from ..collection.card_fields import ENTIRE_CARD
from ..gemini.gemini_client import GeminiClient
from ..gemini.gemini_error import GeminiError
from ..gemini.prompts import DIFFICULTIES
from ..settings.settings import LANGUAGES
from .panel_dock import SIDES
from .read_aloud import SETTINGS as VOICE_SETTINGS

if TYPE_CHECKING:
    from .tutor_panel import TutorPanel

# What the settings page may change, besides the difficulty.
SETTINGS = (
    "hsk_level",
    "sentences",
    "show_pinyin",
    "show_model_pinyin",
    "show_jyutping",
    "write_ahead",
    "cantonese",
    "southern",
    *VOICE_SETTINGS.values(),
    "read_aloud_speed",
    "read_aloud_volume",
    "keep_audio",
    "new_words_deck",
    "panel_side",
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
        text = str(value["text"])
        if value.get("cantonese") or CantoneseDetector.is_cantonese(text):
            return panel.cantonese_version.look_up(text, int(value["index"]))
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

    def _on_typed(self, value: list) -> None:
        """Keep what is in the answer box, so that it is still there when you come back."""
        panel = self._panel
        passage_key, answer = value
        if passage_key == panel.state.passage_key:  # not one that you have just left
            panel.session.answer, panel.session.has_earlier = answer, False
            panel.keep_work()
            panel.read_aloud.prepare()

    def _on_earlier(self, _) -> None:
        """Show your earlier answer, and its corrections."""
        panel = self._panel
        if panel.session.has_earlier:
            panel.session.show_work(panel.mandarin, panel.cantonese)
            panel.keep_work()
            panel.cantonese_version.add_if_missing()
            panel.render()

    def _on_restart(self, _) -> None:
        """Try the same text again from an empty box."""
        panel, session = self._panel, self._panel.session
        if panel.work or not session.is_started:
            return
        panel.keep_work()
        panel.retries.cancel(session)
        panel.session = session.afresh()
        panel.render()

    def _on_turn(self, step: int) -> None:
        """Go to the text before (-1) or after (1) this one."""
        panel, session = self._panel, self._panel.session
        if panel.work:
            return
        saved = panel.passage_store.for_word(session.note_id, session.word)
        here = next((i for i, passage in enumerate(saved) if passage is session.passage), None)
        if here is not None and 0 <= here + step < len(saved):
            panel.open_passage(saved[here + step])
            panel.render()

    def _on_hint(self, _) -> None:
        panel, version = self._panel, self._panel.cantonese_version
        panel.session.hints = 1 if version.is_missing_for_hints else panel.session.hints + 1
        version.add_if_missing()
        panel.render()

    def _on_reveal(self, _) -> None:
        self._panel.session.revealed = True
        self._panel.keep_work()
        self._panel.cantonese_version.add_if_missing()
        self._panel.render()

    def _on_hide(self, _) -> None:
        """Hide the model answer again. What you typed stays."""
        self._panel.session.revealed = False
        self._panel.keep_work()
        self._panel.render()

    def _on_cantonese(self, _) -> None:
        """Try again to add the Cantonese version."""
        self._panel.cantonese_version.add_if_missing()
        self._panel.render()

    def _on_check(self, answer: str) -> None:
        panel, passage = self._panel, self._panel.session.passage
        if not passage or not answer or panel.work:
            return
        panel.session.answer, panel.session.has_earlier = answer, False
        panel.keep_work()
        panel.retries.cancel(panel.session)
        panel.answer_checker.check(passage, answer)

    def _on_retry(self, wanted: bool) -> None:
        """Send the refused request again when Google allows it, or don't after all."""
        panel = self._panel
        if wanted:
            panel.retries.start()
        else:
            panel.retries.cancel(panel.session)
        panel.render()

    # --- reading aloud -----------------------------------------------------------

    def _on_speak(self, value: list) -> None:
        name, click = value
        self._panel.read_aloud.speak(name, click)

    def _on_hush(self, _) -> None:
        self._panel.read_aloud.stop()

    def _on_forget(self, _) -> None:
        """Delete the recordings, and keep no more."""
        self._panel.read_aloud.forget_audio()

    def _on_voice(self, value: list) -> None:
        """What to do with the voice for a language."""
        read_aloud = self._panel.read_aloud
        wanted, language = value
        if wanted == "download":
            read_aloud.download(language)
        elif wanted == "cancel":
            read_aloud.cancel_download(language)
        elif wanted == "delete":
            read_aloud.delete(language)
        elif wanted == "hide":
            self._on_set([VOICE_SETTINGS[language], False])
            tooltip(
                f"Play buttons hidden. To get them back, tick “Read {language.capitalize()} aloud” "
                "in the panel's settings.",
                period=6000,
            )
        elif wanted == "about":
            openLink(read_aloud.about(language))

    # --- which word to practise --------------------------------------------------

    def _on_field(self, name: str | None) -> None:
        """The field with the word, ENTIRE_CARD, or None to let the add-on choose."""
        panel = self._panel
        if panel.locked or not mw.reviewer.card:
            return
        note = mw.reviewer.card.note()
        if name not in (None, ENTIRE_CARD, *note.keys()):
            return
        panel.note_type_fields.choose(note, [name, None])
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
        if name == "panel_side" and setting not in SIDES:
            return
        if name == "hsk_level":
            self._settings.put("hsk_auto", not setting)  # 0 means automatic
        if name != "hsk_level" or setting:
            self._settings.put(name, setting)
        if name in ("read_aloud_speed", "read_aloud_volume"):
            return  # the page shows it already, and a redraw would cut in on you
        if name == "write_ahead" and setting:
            panel.passage_writer.start_now()
        if name == "sentences":
            panel.sentences_changed()
        if name == "southern":
            panel.use_chosen_words(panel.session.passage)
        if name == "cantonese":
            self._cantonese_changed()
        if name == "panel_side":
            panel.dock.remember()
            panel.dock.put_in_place()
        panel.render()

    def _on_practising(self, language: str) -> None:
        """Choose Mandarin, Cantonese or both."""
        if language in LANGUAGES:
            self._settings.practise(language)
            self._cantonese_changed()
            self._panel.render()

    def _cantonese_changed(self) -> None:
        panel = self._panel
        if self._settings.cantonese_on:
            threading.Thread(target=panel.cantonese.load, daemon=True).start()
        panel.cantonese_version.add_if_missing()

    def _on_shortcut(self, _) -> None:
        self._panel.shortcut.ask(on_done=self._panel.render)

    def _on_update(self, wanted: str) -> None:
        """Look for a newer version, or get it."""
        if wanted == "download":
            self._panel.update_check.download()
        else:
            self._panel.update_check.start()

    def _on_models(self, choice: list) -> None:
        self._settings.put("model_order", choice)
        self._panel.render()

    def _on_find_models(self, _) -> None:
        self._panel.model_adder.look()

    def _on_add_model(self, id_: str) -> None:
        self._panel.model_adder.add(id_)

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

        self._check_key(GeminiClient(key, []), done)

    def _check_key(self, client: GeminiClient, done: Callable) -> None:
        """The result is dropped if the card changed meanwhile."""
        panel, session = self._panel, self._panel.session

        def success(result) -> None:
            if session is panel.session:
                session.checking_key = False
                done(result)
                panel.render()

        def failure(error: Exception) -> None:
            if session is panel.session:
                session.checking_key = False
                panel.show_failure("key", error)
            if not isinstance(error, GeminiError):
                raise error

        session.checking_key, session.error, session.key_error = True, None, ""
        panel.render()
        panel.background_tasks.run(client.check_key, success, failure)
