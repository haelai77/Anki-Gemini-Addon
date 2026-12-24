"""The Cantonese version of the model answer."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..cantonese.cantonese import Cantonese
from ..gemini.gemini_error import GeminiError
from ..settings.settings import Settings

if TYPE_CHECKING:
    from .tutor_panel import TutorPanel


class CantoneseVersion:
    """Shows it under the model answer, and has it written if the text came without one."""

    def __init__(self, panel: TutorPanel, cantonese: Cantonese, settings: Settings) -> None:
        self._panel = panel
        self._cantonese = cantonese
        self._settings = settings
        self._being_translated: list[dict] = []  # texts whose version is being written

    def add_if_missing(self) -> None:
        """Write the Cantonese version of a text from before you turned Cantonese on."""
        panel, passage = self._panel, self._panel.session.passage
        if not panel.session.shows_model_answer or not self._settings.cantonese_on:
            return
        if passage.get("cantonese") or any(other is passage for other in self._being_translated):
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
        """What to show under the model answer, or None if Cantonese is off."""
        session = self._panel.session
        if not self._settings.cantonese_on or not session.shows_model_answer:
            return None
        text = session.passage.get("cantonese", "")
        simplified = self._settings.cantonese_simplified
        return {
            "html": self._cantonese.ruby_html(text, simplified) if text else "",
            "error": session.cantonese_error,
        }

    def look_up(self, shown: str, index: int) -> dict | None:
        """The page may show simplified characters, but the dictionary needs the original."""
        text = (self._panel.session.passage or {}).get("cantonese", "")
        simplified = self._settings.cantonese_simplified
        start = self._cantonese.shown(text, simplified).find(shown)
        if start < 0:
            return None
        return self._cantonese.lookup.look_up(text[start : start + len(shown)], index, simplified)
