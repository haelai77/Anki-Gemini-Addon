"""The things Gemini is asked to do: write a text, mark an answer, translate to Cantonese."""

from __future__ import annotations

import unicodedata

from . import prompts
from .gemini_client import GeminiClient
from .gemini_error import GeminiError

EMPTY = "Gemini returned an empty text. Try again."


class Tutor:
    """Asks Gemini and checks that the reply can be used. Raises GeminiError if not."""

    def __init__(self, client: GeminiClient) -> None:
        self._client = client

    def write_passage(
        self,
        word: str,
        meaning: str,
        known: list[str],
        difficulty: str,
        hsk: int,
        sentences: int = 3,
        avoid: list[str] = (),
        rejected: list[str] = (),
        ahead: bool = False,
        cantonese: bool = False,
        southern: bool = False,
    ) -> dict:
        """An English text to translate and its model Chinese answer.

        ``known`` are the words you have studied and ``avoid`` the texts you have had.
        ``rejected`` are words of an earlier attempt that you don't know. ``ahead``: nobody asked
        for it yet, so spare the models with few free requests. ``cantonese`` adds that version.
        ``southern``: use the words of southern China.
        """
        prompt = prompts.passage_prompt(
            word, meaning, known, difficulty, hsk, sentences, avoid, rejected, cantonese, southern
        )
        schema = prompts.PASSAGE_SCHEMA
        if cantonese:
            schema = prompts.with_cantonese(schema)
        reply, model = self._ask(prompt, schema, ahead)
        if not (reply.get("english") and reply.get("chinese")):
            raise GeminiError(EMPTY)
        chinese = str(reply["chinese"])
        passage = {
            "english": str(reply["english"]),
            "chinese": chinese,
            "model": model,
            "readings": self._usable_readings(reply.get("readings"), chinese),
        }
        if reply.get("cantonese"):
            passage["cantonese"] = str(reply["cantonese"])
        return passage

    def translate_to_cantonese(self, english: str, chinese: str) -> str:
        """The Cantonese version of a text that was written without one."""
        prompt = prompts.cantonese_prompt(english, chinese)
        reply, _ = self._ask(prompt, prompts.CANTONESE_SCHEMA)
        if not reply.get("cantonese"):
            raise GeminiError(EMPTY)
        return str(reply["cantonese"])

    def check_answer(
        self, english: str, model_answer: str, answer: str, hsk: int, southern: bool = False
    ) -> dict:
        """Corrections, as Gemini gives them. ``Feedback`` makes them ready to show."""
        prompt = prompts.feedback_prompt(english, model_answer, answer, hsk, southern)
        reply, model = self._ask(prompt, prompts.FEEDBACK_SCHEMA)
        return {**reply, "model": model}

    def check_cantonese(
        self, english: str, mandarin: str, model_answer: str, answer: str
    ) -> dict:
        """The same for an answer in Cantonese. ``model_answer`` is empty if there is none in
        Cantonese yet, and then the reply has one."""
        prompt = prompts.cantonese_feedback_prompt(english, mandarin, model_answer, answer)
        schema = prompts.FEEDBACK_SCHEMA
        if not model_answer:
            schema = prompts.with_cantonese(schema)
        reply, model = self._client.ask(prompts.CANTONESE_TUTOR, prompt, schema)
        return {**reply, "model": model}

    def _ask(self, prompt: str, schema: dict, ahead: bool = False) -> tuple[dict, str]:
        return self._client.ask(prompts.system_prompt(schema), prompt, schema, ahead)

    @staticmethod
    def _usable_readings(listed, text: str) -> list[list[str]]:
        """[phrase, character, pinyin] for each usable entry about ``text``."""
        if not isinstance(listed, list):
            return []
        rows = [
            [
                unicodedata.normalize("NFC", str(row.get(name, "")).strip())
                for name in ("phrase", "character", "pinyin")
            ]
            for row in listed
            if isinstance(row, dict)
        ]
        usable = []
        for phrase, char, pinyin in rows:
            if len(char) != 1 or not pinyin:
                continue
            if phrase not in text and text.count(char) == 1:
                # Copied badly, but only one place can be meant.
                place = text.index(char)
                phrase = text[max(place - 2, 0) : place + 3]
            usable.append([phrase, char, pinyin.lower()])
        return usable
