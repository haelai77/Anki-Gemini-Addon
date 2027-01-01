"""The Cantonese version of the model answer."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..cantonese.cantonese import Cantonese
from ..gemini.gemini_error import GeminiError
from ..practice.hints import Hints
from ..settings.settings import Settings

if TYPE_CHECKING:
    from .tutor_panel import TutorPanel


class CantoneseVersion:
    """Shows it with the Mandarin one, and has it written if the text came without one."""

    def __init__(self, panel: TutorPanel, cantonese: Cantonese, settings: Settings) -> None:
        self._panel = panel
        self._cantonese = cantonese
        self._settings = settings
        self._being_translated: list[dict] = []  # texts whose version is being written

    @property
    def _is_wanted(self) -> bool:
        """You turned it on, or answered in Cantonese."""
        feedback = self._panel.session.feedback
        return self._settings.cantonese_on or bool(feedback and feedback.is_cantonese)

    @property
    def comes_first(self) -> bool:
        """You practise Cantonese, or answered in it."""
        feedback = self._panel.session.feedback
        return self._settings.cantonese_first or bool(feedback and feedback.is_cantonese)

    @property
    def is_missing_for_hints(self) -> bool:
        """The hints should be in Cantonese, but the text has no Cantonese version yet."""
        return self._settings.cantonese_first and not (self._panel.session.passage or {}).get(
            "cantonese"
        )

    @property
    def is_being_written(self) -> bool:
        passage = self._panel.session.passage
        return any(other is passage for other in self._being_translated)

    @property
    def _is_simplified(self) -> bool:
        if self._settings.cantonese_on:
            return self._settings.cantonese_simplified
        feedback = self._panel.session.feedback
        return bool(feedback and feedback.is_simplified)  # the characters you typed

    @property
    def text(self) -> str:
        """In traditional characters. Nothing if you haven't asked for one or it isn't there yet."""
        passage = self._panel.session.passage
        return passage.get("cantonese", "") if passage and self._is_wanted else ""

    def add_if_missing(self) -> None:
        """Write the Cantonese version of a text that has none."""
        panel, passage = self._panel, self._panel.session.passage
        hints = panel.session.hints and self.is_missing_for_hints
        if not (hints or panel.session.shows_model_answer) or not self._is_wanted:
            return
        if passage.get("cantonese") or self.is_being_written:
            return

        def finished() -> None:
            self._being_translated = [
                other for other in self._being_translated if other is not passage
            ]

        def success(text: str) -> None:
            finished()
            passage["cantonese"] = text
            panel.passage_store.save()
            if passage is panel.session.passage:
                panel.render()

        def failure(error: Exception) -> None:
            finished()
            expected = isinstance(error, GeminiError)
            if passage is panel.session.passage:
                panel.session.cantonese_error = str(error) if expected else "Something went wrong."
                panel.render()
            if not expected:
                raise error

        def translate() -> str:
            text = panel.tutor.translate_to_cantonese(passage["english"], passage["chinese"])
            return self._cantonese.cleaner.clean(text)

        panel.session.cantonese_error = ""
        self._being_translated.append(passage)
        panel.background_tasks.run(translate, success, failure)

    def to_page(self) -> dict | None:
        """What to show with the Mandarin model answer, or None if there is no need for it."""
        session = self._panel.session
        if not self._is_wanted or not session.shows_model_answer:
            return None
        text = session.passage.get("cantonese", "")
        return {
            "html": self._cantonese.ruby_html(text, self._is_simplified) if text else "",
            "error": session.cantonese_error,
            "first": self.comes_first,
        }

    def hints(self, word: str) -> list[dict]:
        """Every hint there is, from the Cantonese version."""
        text, tools = self._panel.session.passage["cantonese"], self._cantonese
        spans = tools.lookup.word_spans(text)
        syllables = tools.annotator.annotate(text, self._is_simplified)
        return Hints(text, spans, syllables).steps(tools.dictionary.traditional(word))

    def look_up(self, shown: str, index: int) -> dict | None:
        """The page may show simplified characters, but the dictionary needs the original. For
        your own answer and what is said about it, there is none to look in."""
        text = (self._panel.session.passage or {}).get("cantonese", "")
        simplified = self._is_simplified
        start = self._cantonese.shown(text, simplified).find(shown)
        if start < 0:
            text, start = self._cantonese.dictionary.traditional(shown), 0
            simplified = text != shown
        return self._cantonese.lookup.look_up(text[start : start + len(shown)], index, simplified)
