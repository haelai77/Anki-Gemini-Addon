"""Turns Gemini's marking of your answer into what the panel shows."""

from __future__ import annotations

from ..cantonese.cantonese import Cantonese
from ..gemini.gemini_model import GeminiModel
from ..mandarin.mandarin import Mandarin
from .answer_comparer import AnswerComparer

VERDICTS = {"correct": "Correct", "minor_issues": "Nearly right", "incorrect": "Not quite"}
NATURALNESS = ("Confusing", "Awkward", "Translated", "Natural", "Native")  # from 1 to 5


class Feedback:
    """The corrections to one answer, checked so that they agree with each other."""

    def __init__(
        self,
        answer: str,
        reply: dict,
        passage: dict,
        mandarin: Mandarin,
        cantonese: Cantonese,
    ) -> None:
        """``reply`` is what ``Tutor.check_answer`` gives, or just a verdict. Its
        "is_cantonese" is true if the answer was marked as Cantonese."""
        self.answer = answer  # as you typed it
        self.reply = reply  # as Gemini gave it
        self.is_cantonese = bool(reply.get("is_cantonese"))
        self._language = cantonese.script_of(answer) if self.is_cantonese else mandarin
        if self.is_cantonese:
            answer, reply = self._language.in_traditional(answer, reply)
        self._answer, self._reply = answer, reply
        model_answer = passage.get("cantonese", "") if self.is_cantonese else passage["chinese"]
        self._model_answer = self._language.cleaner.clean(model_answer)
        self._readings = [] if self.is_cantonese else passage.get("readings", [])
        self._comparer = AnswerComparer(answer)
        # Punctuation doesn't count, even when Gemini lists it.
        self._mistakes = [
            mistake
            for mistake in reply.get("mistakes") or []
            if not self._comparer.same_sentence(*_fix(mistake))
        ]
        corrected = self._text("corrected")
        self._corrected = self._comparer.match_fixes(
            corrected, list(map(_fix, self._mistakes)), self._model_answer
        )
        self.verdict = self._checked_verdict(corrected)
        self._page = self._describe()

    def to_page(self) -> dict:
        """What the page draws."""
        return self._page

    @property
    def is_simplified(self) -> bool:
        """Whether a Cantonese answer was typed in simplified characters."""
        return self.is_cantonese and self._language.is_simplified

    def to_say(self, name: str) -> tuple[str, list]:
        """The "marked" or "natural" sentence for reading aloud, with Gemini's readings. In
        Cantonese it is in traditional characters, whichever you typed."""
        if name == "natural":
            return self._text("natural"), []
        text = self._answer if self.verdict == "correct" else self._corrected
        return text, self._readings

    def _text(self, name: str) -> str:
        return self._language.cleaner.clean(str(self._reply.get(name) or "")).strip()

    def _checked_verdict(self, gemini_corrected: str) -> str:
        """Gemini's verdict, unless its own corrections say otherwise."""
        same_sentence = self._comparer.same_sentence
        verdict = self._reply.get("verdict")
        if verdict not in VERDICTS:
            verdict = "minor_issues"
        nothing_left = same_sentence(self._corrected, self._answer) and not self._mistakes
        if nothing_left and (
            self._reply.get("mistakes") or not same_sentence(self._corrected, gemini_corrected)
        ):
            return "correct"
        if verdict == "correct" and self._mistakes:
            return "minor_issues"  # never call it correct and hide what Gemini listed
        return verdict

    def _describe(self) -> dict:
        same_sentence, plain_html = self._comparer.same_sentence, self._language.plain_html
        is_correct = self.verdict == "correct"
        corrected, natural = self._corrected, self._text("natural")
        show_corrected = (
            not is_correct and corrected and not same_sentence(corrected, self._answer)
        )
        already_shown = (corrected, self._answer, self._model_answer)
        show_natural = natural and not any(same_sentence(natural, text) for text in already_shown)
        return {
            "answer": self.answer,
            "verdict": self.verdict,
            "marker": GeminiModel.name_of(self._reply.get("model", "")),
            "label": VERDICTS[self.verdict],
            "cantonese": self.is_cantonese,
            "marked_html": self._marked_html() if is_correct or show_corrected else "",
            "natural_html": self._language.ruby_html(natural) if show_natural else "",
            "mistakes": [
                {
                    "wrote_html": plain_html(mistake.get("wrote")),
                    "better_html": plain_html(mistake.get("better")),
                    "why_html": plain_html(mistake.get("why")),
                }
                for mistake in ([] if is_correct else self._mistakes)
            ],
            "tip_html": plain_html(self._reply.get("tip")),
            "naturalness": self._naturalness(),
            "unexplained": not is_correct and not self._mistakes and not show_corrected,
        }

    def _naturalness(self) -> dict | None:
        """How natural your answer sounds. Older answers have no score."""
        score = self._reply.get("naturalness")
        if score not in range(1, len(NATURALNESS) + 1):
            return None
        if self.verdict != "correct":
            score = min(score, 4)  # a native speaker wouldn't make the mistake
        return {
            "score": int(score),
            "label": NATURALNESS[int(score) - 1],
            "why_html": self._language.plain_html(self._reply.get("sounds")),
        }

    def _marked_html(self) -> str:
        """Your answer if it is correct. Otherwise the corrected one, with what is new highlighted
        and what is gone crossed out."""
        if self.verdict == "correct":
            return self._language.ruby_html(self._answer, self._readings)
        new, dropped = self._comparer.changes(self._corrected)
        return self._language.ruby_html(self._corrected, self._readings, dropped, changed=new)


def _fix(mistake: dict) -> tuple[str, str]:
    return str(mistake.get("wrote")), str(mistake.get("better"))
