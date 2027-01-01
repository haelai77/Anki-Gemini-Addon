"""Works out what the page draws."""

from __future__ import annotations

import time
from pathlib import Path
from typing import TYPE_CHECKING

from aqt import mw

from ..gemini.gemini_model import MODELS_BY_ID, GeminiModel
from ..gemini.model_usage import ModelUsage
from ..gemini.prompts import DIFFICULTIES
from ..practice.answer_comparer import AnswerComparer
from ..practice.hints import Hints

if TYPE_CHECKING:
    from .tutor_panel import TutorPanel


def _installed_at() -> int:
    """When the add-on's files were installed; 0 while Anki is replacing them."""
    try:
        return (Path(__file__).parents[1] / "web" / "panel.js").stat().st_mtime_ns
    except OSError:
        return 0


RUNNING_SINCE = _installed_at()


class PanelState:
    """Collects everything that ``gct.render`` in panel.js needs. It changes nothing."""

    def __init__(self, panel: TutorPanel) -> None:
        self._panel = panel

    def to_page(self) -> dict:
        panel, session, settings = self._panel, self._panel.session, self._panel.settings
        card = self._card()
        note = self._note(card)
        updated = _installed_at() != RUNNING_SINCE
        if updated:  # the page is new but this code is still the old one
            note = "The add-on has been updated. Restart Anki to use it."
            card = None
        has_key = bool(settings.get("api_key"))
        view = "note" if note else "practice" if has_key else "setup"
        if session.editing_key and not updated:
            view = "setup"
        passage = session.passage or {"english": "", "chinese": ""}
        hints, version = self._hints(), panel.cantonese_version
        no_hints_yet = self._may_hint and version.is_missing_for_hints
        return {
            "view": view,
            "note": note,
            "word": session.word,
            "card": card,
            "known": len(panel.learner.vocabulary.words),
            "has_key": has_key,
            "can_set": has_key and not updated,
            "practising": settings.practising,
            "key_error": session.key_error,
            "settings": {
                "sentences": settings.get("sentences"),
                "show_pinyin": settings.get("show_pinyin"),
                "show_model_pinyin": settings.get("show_model_pinyin"),
                "show_jyutping": settings.get("show_jyutping"),
                "write_ahead": settings.get("write_ahead"),
                "southern": bool(settings.get("southern")),
                "cantonese": settings.get("cantonese") if settings.cantonese_on else "off",
                "new_words_deck": settings.get("new_words_deck"),
                "panel_side": settings.get("panel_side"),
            },
            "shortcut": panel.shortcut.to_page(),
            "update": panel.update_check.to_page(),
            "more_models": panel.model_adder.to_page(),
            "voice": panel.read_aloud.to_page(),
            "decks": panel.new_word_cards.decks(),
            "models": self._models(),
            "own_order": bool(settings.get("model_order")),
            "resets": ModelUsage.next_reset().strftime("%H:%M"),
            "writer": GeminiModel.name_of(passage.get("model", "")),
            "hsk": panel.learner.hsk,
            "hsk_auto": bool(settings.get("hsk_auto")),
            "hsk_found": bool(panel.learner.detected_hsk),
            "levels": self._difficulties(),
            "level": panel.difficulty,
            "work": panel.work,
            "paused": panel.passage_writer.is_paused,
            "error": self._error(),
            "passage": self.passage_key,
            "english": passage["english"],
            "place": self._place(),
            "answer": session.answer,
            "has_earlier": session.has_earlier,
            "hints": hints[: session.hints],
            "more_hints": len(hints) > session.hints
            or (no_hints_yet and not version.is_being_written),
            "hints_wait": no_hints_yet and version.is_being_written,
            "hints_error": session.cantonese_error if no_hints_yet else "",
            "revealed": session.revealed,
            "feedback": session.feedback.to_page() if session.feedback else None,
            "model_html": self._model_answer_html(),
            "cantonese": panel.cantonese_version.to_page(),
            "new_words": self._new_words(),
        }

    @property
    def passage_key(self) -> str:
        """Tells the page when it is showing another text."""
        session = self._panel.session
        return f"{session.note_id}|{session.passage['english'] if session.passage else ''}"

    def _error(self) -> dict | None:
        """The page counts down by itself, so it needs the time that is left."""
        error = self._panel.session.error
        if not error or error["fix"] != "minute":
            return error
        return {**error, "left": max(error["until"] - time.time(), 0)}

    def _place(self) -> list[int]:
        """Which of this word's saved texts is shown, counted from 1, and how many there are."""
        session = self._panel.session
        saved = self._panel.passage_store.for_word(session.note_id, session.word)
        return [
            next((i for i, passage in enumerate(saved, 1) if passage is session.passage), 0),
            len(saved),
        ]

    def _note(self, card: dict | None) -> str:
        """What to say instead of the exercise, if there is nothing to do yet."""
        session, locked = self._panel.session, self._panel.locked
        if not session.word:
            if card and card["off"]:
                return f"Practice is off for “{card['type']}” cards."
            if card and card["words"] and not card["other_language"]:
                return "Couldn't tell which word to practise on this card."
            return "Nothing to practise on this card. Keep reviewing."
        if locked and self._panel.work == "create":
            return "Writing a text for this card… You can keep reviewing."
        if locked and session.passage:
            return "Your text is ready. Show the answer to practise this word."
        if locked:
            return "Show the answer to practise this word."
        return ""

    def _card(self) -> dict | None:
        """The words to choose from on this card. Nothing while its answer is hidden."""
        card = mw.reviewer.card
        if self._panel.locked or not card:
            return None
        note, note_type_fields = card.note(), self._panel.note_type_fields
        choice = note_type_fields.choice(note.mid)
        fields = note_type_fields.fields_for(note.mid)
        words, meanings = fields.options(note.fields)
        return {
            "id": note.id,
            "type": note.note_type()["name"],
            "words": words,
            "meanings": [[name, text[:80], in_use] for name, text, in_use in meanings],
            "off": note_type_fields.is_off(note.mid),
            "other_language": fields.is_other_language(note.fields),
            "yours": choice != [None, None],
            "chosen": choice,
        }

    def _models(self) -> list[dict]:
        usage = self._panel.client.usage
        return [
            {
                "id": model.id,
                "name": model.name,
                "on": on,
                "added": model.id not in MODELS_BY_ID,
                "off_because": "" if on else model.off_because,
                "sent": usage.sent_today(model.id),
                "limit": usage.daily_limit(model),
                "per_minute": model.per_minute,
                "used_up": usage.is_used_up(model.id),
            }
            for model, on in GeminiModel.in_order(self._panel.settings.get("model_order"))
        ]

    def _difficulties(self) -> list[tuple[str, str]]:
        next_level = min(self._panel.learner.hsk + 1, 9)
        return [
            (difficulty, f"{label} (HSK {next_level})" if difficulty == "next" else label)
            for difficulty, label in DIFFICULTIES.items()
        ]

    @property
    def _may_hint(self) -> bool:
        session = self._panel.session
        return bool(session.passage) and not (self._panel.locked or session.shows_model_answer)

    def _hints(self) -> list[dict]:
        """Every hint for the text, until the model answer makes them pointless."""
        panel, session = self._panel, self._panel.session
        if not self._may_hint or panel.cantonese_version.is_missing_for_hints:
            return []
        if panel.settings.cantonese_first:
            return panel.cantonese_version.hints(session.word)
        answer = panel.mandarin.cleaner.clean(session.passage["chinese"])
        new = panel.vocabulary_here.new_spans(answer)
        annotator = panel.mandarin.annotator
        spans, syllables = annotator.word_spans(answer), annotator.annotate(answer, session.readings)
        return Hints(answer, spans, syllables).steps(session.word, new)

    def _model_answer_html(self) -> str:
        """The model answer with new words marked. Not needed if your answer is the same."""
        panel, session = self._panel, self._panel.session
        if not session.shows_model_answer:
            return ""
        answer = panel.mandarin.cleaner.clean(session.passage["chinese"])
        if session.feedback and AnswerComparer.same_sentence(session.feedback.answer, answer):
            return ""
        new = panel.vocabulary_here.new_spans(answer)
        return panel.mandarin.ruby_html(answer, session.readings, new=new)

    def _new_words(self) -> list[dict]:
        panel, session = self._panel, self._panel.session
        if not session.shows_model_answer:
            return []
        return panel.new_word_list.describe(session.passage, panel.vocabulary_here)
