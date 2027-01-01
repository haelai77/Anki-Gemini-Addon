"""Has your answers marked."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..cantonese.cantonese_detector import CantoneseDetector
from ..gemini.gemini_error import GeminiError
from ..mandarin.er_ending import ErEnding
from ..practice.answer_comparer import AnswerComparer
from ..practice.feedback import Feedback

if TYPE_CHECKING:
    from .tutor_panel import TutorPanel


class AnswerChecker:
    """Checks in the background. The corrections are saved even if you have moved on by then."""

    def __init__(self, panel: TutorPanel) -> None:
        self._panel = panel
        self._being_checked: list[dict] = []  # texts whose answer Gemini has now

    def is_checking(self, passage: dict | None) -> bool:
        return any(other is passage for other in self._being_checked)

    def check(self, passage: dict, answer: str) -> None:
        """Mark an answer to a text, which need not be the one on screen. It is marked as Cantonese
        if you practise that, or wrote in it."""
        panel, mandarin = self._panel, self._panel.mandarin
        if self.is_checking(passage):
            return
        if passage is panel.session.passage:
            panel.session.error = None
        only_cantonese = panel.settings.cantonese_first
        is_cantonese = only_cantonese or CantoneseDetector.is_cantonese(answer)
        hsk, southern = panel.learner.hsk, bool(panel.settings.get("southern"))

        def success(reply: dict) -> None:
            self._finished(passage)
            if is_cantonese:
                self._note_cantonese(passage, reply)
            elif southern and reply.get("natural"):
                word = passage.get("word", "")
                reply["natural"] = ErEnding.remove(str(reply["natural"]), word)
            self._save(passage, answer, reply)

        def failure(error: Exception) -> None:
            self._finished(passage)
            if passage is panel.session.passage:
                panel.show_failure("check", error)
            if not isinstance(error, GeminiError):
                raise error

        # The model answer itself: no need to spend a request on it.
        in_mandarin = mandarin.cleaner.clean(passage["chinese"])
        if not only_cantonese and AnswerComparer.same_sentence(answer, in_mandarin):
            self._save(passage, answer, {"verdict": "correct"})
            return
        if is_cantonese and (model_answer := passage.get("cantonese")):
            script = panel.cantonese.script_of(answer)
            as_written, _ = script.in_traditional(answer, {"corrected": model_answer})
            if AnswerComparer.same_sentence(as_written, model_answer):
                self._save(passage, answer, {"verdict": "correct", "is_cantonese": True})
                return

        def ask() -> dict:
            english, chinese = passage["english"], passage["chinese"]
            if not is_cantonese:
                return panel.tutor.check_answer(english, chinese, answer, hsk, southern)
            panel.cantonese.load()  # here, so that showing the corrections doesn't have to wait
            return panel.tutor.check_cantonese(
                english, chinese, passage.get("cantonese", ""), answer
            )

        self._being_checked.append(passage)
        panel.render()
        panel.background_tasks.run(ask, success, failure)

    def _note_cantonese(self, passage: dict, reply: dict) -> None:
        """Remember how it was marked. If the text had no Cantonese version, the reply has one."""
        reply["is_cantonese"] = True
        if model_answer := reply.pop("cantonese", ""):
            passage["cantonese"] = self._panel.cantonese.cleaner.clean(str(model_answer))

    def _finished(self, passage: dict) -> None:
        self._being_checked = [other for other in self._being_checked if other is not passage]

    def _save(self, passage: dict, answer: str, reply: dict) -> None:
        """Keep the corrections with the text, and show them if it is on screen."""
        panel = self._panel
        passage["work"].update(checked=answer, reply=reply)
        if passage is not panel.session.passage:
            passage["work"]["unseen"] = True
        panel.passage_store.save()
        if passage is panel.session.passage:
            panel.session.feedback = Feedback(
                answer, reply, passage, panel.mandarin, panel.cantonese
            )
            panel.cantonese_version.add_if_missing()
            panel.render()
            panel.web.eval("gct.showVerdict()")
