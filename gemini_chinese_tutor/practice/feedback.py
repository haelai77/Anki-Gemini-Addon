"""Turns Gemini's marking of your answer into what the panel shows."""

from __future__ import annotations

from ..gemini.gemini_model import GeminiModel
from ..mandarin.mandarin import Mandarin
from .answer_comparer import AnswerComparer

VERDICTS = {"correct": "Correct", "minor_issues": "Nearly right", "incorrect": "Not quite"}


class Feedback:
    """The corrections to one answer, checked so that they agree with each other."""

    def __init__(self, answer: str, reply: dict, passage: dict, mandarin: Mandarin) -> None:
        """``reply`` is what ``Tutor.check_answer`` gives, or just a verdict."""
        self.answer = answer
        self._reply = reply
        self._passage = passage
        self._mandarin = mandarin
        self._comparer = AnswerComparer(answer)
        # Punctuation doesn't count, even when Gemini lists it.
        self._mistakes = [
            mistake
            for mistake in reply.get("mistakes") or []
            if not self._comparer.same_sentence(*_fix(mistake))
        ]
        corrected = self._text("corrected")
        self._corrected = self._comparer.match_fixes(
            corrected, list(map(_fix, self._mistakes)), mandarin.cleaner.clean(passage["chinese"])
        )
        self.verdict = self._checked_verdict(corrected)
        self._page = self._describe()

    def to_page(self) -> dict:
        """What the page draws."""
        return self._page

    def _text(self, name: str) -> str:
        return self._mandarin.cleaner.clean(str(self._reply.get(name) or "")).strip()

    def _checked_verdict(self, gemini_corrected: str) -> str:
        """Gemini's verdict, unless its own corrections say otherwise."""
        same_sentence = self._comparer.same_sentence
        verdict = self._reply.get("verdict")
        if verdict not in VERDICTS:
            verdict = "minor_issues"
        nothing_left = same_sentence(self._corrected, self.answer) and not self._mistakes
        if nothing_left and (
            self._reply.get("mistakes") or not same_sentence(self._corrected, gemini_corrected)
        ):
            return "correct"
        if verdict == "correct" and self._mistakes:
            return "minor_issues"  # never call it correct and hide what Gemini listed
        return verdict

    def _describe(self) -> dict:
        same_sentence, plain_html = self._comparer.same_sentence, self._mandarin.plain_html
        is_correct = self.verdict == "correct"
        corrected, natural = self._corrected, self._text("natural")
        show_corrected = (
            not is_correct and corrected and not same_sentence(corrected, self.answer)
        )
        already_shown = (corrected, self.answer, self._passage["chinese"])
        show_natural = natural and not any(same_sentence(natural, text) for text in already_shown)
        return {
            "answer": self.answer,
            "verdict": self.verdict,
            "marker": GeminiModel.name_of(self._reply.get("model", "")),
            "label": VERDICTS[self.verdict],
            "corrected_html": self._corrected_html() if show_corrected else "",
            "natural_html": self._mandarin.ruby_html(natural) if show_natural else "",
            "mistakes": [
                {
                    "wrote_html": plain_html(mistake.get("wrote")),
                    "better_html": plain_html(mistake.get("better")),
                    "why_html": plain_html(mistake.get("why")),
                }
                for mistake in ([] if is_correct else self._mistakes)
            ],
            "tip_html": plain_html(self._reply.get("tip")),
            "unexplained": not is_correct and not self._mistakes and not show_corrected,
        }

    def _corrected_html(self) -> str:
        """The corrected answer, with what is new highlighted and what is gone crossed out."""
        new, dropped = self._comparer.changes(self._corrected)
        readings = self._passage.get("readings", [])
        return self._mandarin.ruby_html(self._corrected, readings, dropped, changed=new)


def _fix(mistake: dict) -> tuple[str, str]:
    return str(mistake.get("wrote")), str(mistake.get("better"))
