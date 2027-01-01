"""Small Gemini client: sends a prompt, returns parsed JSON, falls back between models."""

from __future__ import annotations

import json
import re
import time

import requests

from .gemini_error import GeminiError
from .gemini_model import MODELS_BY_ID
from .model_usage import ModelUsage

SLOW = 25  # seconds to wait for one model before trying the next
# Texts written before you ask for them leave models with fewer free requests a day alone,
# so that those are there for marking and for the texts you do ask for.
PLENTY = 100
PAUSE = 60  # seconds to leave a model alone after too many requests, if Google gives no time
LONGEST_PAUSE = 600

MODELS_URL = "https://generativelanguage.googleapis.com/v1beta/models"
URL = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"

DAILY = "Today's free Gemini requests are used up."
MINUTE = "Rate limited by Google. Try again in a minute."
# Google lists models for every job together. These words are in the names of those that can think
# and write, but are made for something else. One that gets through is tried before it is added.
OTHER_JOBS = ("image", "banana", "robotics", "computer-use", "customtools", "tts", "audio", "live")
TRIAL = {
    "type": "object",
    "properties": {"chinese": {"type": "string"}},
    "required": ["chinese"],
}

OFFLINE = "Couldn't reach Google. Check your internet connection."
UNKNOWN = "unknown error"
BAD_KEY = "Google didn't accept this key. Copy the whole key again, or create a new one."


class GeminiClient:
    """Talks to Google with your key, using the first of your models that answers."""

    def __init__(self, api_key: str, models: list[str], usage: ModelUsage | None = None) -> None:
        self.api_key = api_key
        self.models = models  # ids, in the order to try them
        self.usage = usage or ModelUsage()
        self._blocked: dict[str, tuple[float, str]] = {}  # until when, and why
        self._no_thinking: set[str] = set()  # models that refuse a thinking level

    def use_key(self, key: str) -> None:
        """Limits belong to a key's Google project, so changing it starts afresh."""
        if key != self.api_key:
            if self.api_key:
                self.usage.clear()
            self.api_key = key
            self._blocked.clear()

    def check_key(self) -> None:
        """Raise GeminiError if Google rejects the key. Uses no generation quota."""
        if not self.api_key.isascii():
            raise GeminiError("That doesn't look like a key. Copy it from Google again.", "key")
        self._listed(1)

    def offered_models(self) -> list[str]:
        """Ids of the models Google has for writing texts. Uses no generation quota."""
        listed = self._listed(1000).json().get("models", [])
        return [model["name"].removeprefix("models/") for model in listed if _writes_texts(model)]

    def try_model(self, model: str) -> None:
        """Raise GeminiError if your key can't use this model. Takes one request."""
        try:
            self._call(model, "Translate into Chinese.", "Hello", TRIAL)
        except _TryNextModel as error:
            if self.usage.limits.get(model) == 0:
                raise GeminiError("Google gives your key no free requests for it.") from None
            raise GeminiError(str(error) or "It has no requests left now. Try again later.") from None

    def _listed(self, most: int) -> requests.Response:
        """Google's list of models, which it only gives for a good key."""
        try:
            response = requests.get(
                MODELS_URL,
                params={"pageSize": most},
                headers={"x-goog-api-key": self.api_key},
                timeout=(10, 20),
            )
        except requests.RequestException:
            raise GeminiError(OFFLINE) from None
        if response.status_code in (400, 401, 403):
            raise GeminiError(_refusal(response), "key")
        if response.status_code != 200:
            raise GeminiError("Google couldn't check the key right now. Try again.")
        return response

    def ask(self, system: str, prompt: str, schema: dict, ahead: bool = False) -> tuple[dict, str]:
        """The reply, and which model gave it.

        ``ahead``: nobody asked for it yet, so spare the models with few free requests.
        """
        left = [model for model in self.models if not self.usage.is_used_up(model)]
        if not left:
            raise GeminiError(DAILY, "daily")
        if ahead:
            left = [model for model in left if self._has_plenty(model)] or left
        now = time.time()
        waiting = {
            model: self._blocked[model][1]
            for model in left
            if self._blocked.get(model, (0,))[0] > now
        }
        # If all of them had trouble a moment ago, try again when you ask: it may have passed.
        # Not after a rate limit (no reason noted), where Google would only refuse again.
        again = len(waiting) == len(left) and not ahead
        problem = next(filter(None, waiting.values()), "")
        for model in left:
            if model in waiting and not (again and waiting[model]):
                continue
            try:
                return self._call(model, system, prompt, schema), model
            except _TryNextModel as error:
                self._blocked[model] = (now + error.pause, str(error))
                problem = str(error) or problem
        if all(map(self.usage.is_used_up, self.models)):
            raise GeminiError(DAILY, "daily")
        wait = 0 if problem else self._seconds_until_free()
        raise GeminiError(problem or MINUTE, "minute" if wait else "", wait)

    def _seconds_until_free(self) -> float:
        """How long until one of your models has room again, going by its limit per minute."""
        now = time.time()
        free_at = [
            self._blocked.get(model, (0,))[0]
            for model in self.models
            if not self.usage.is_used_up(model)
        ]
        return max(min(free_at, default=0) - now, 0)

    def _has_plenty(self, model: str) -> bool:
        limit = self.usage.daily_limit(MODELS_BY_ID[model]) if model in MODELS_BY_ID else None
        return limit is None or limit >= PLENTY

    def _call(self, model: str, system: str, prompt: str, schema: dict) -> dict:
        """One request to one model."""
        generation: dict = {
            "responseMimeType": "application/json",
            "responseJsonSchema": schema,
        }
        thinking = model not in self._no_thinking
        if thinking:
            generation["thinkingConfig"] = {"thinkingLevel": "LOW"}
        try:
            response = requests.post(
                URL.format(model),
                headers={"x-goog-api-key": self.api_key},
                json={
                    "systemInstruction": {"parts": [{"text": system}]},
                    "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                    "generationConfig": generation,
                },
                timeout=(10, SLOW),
            )
        except requests.ConnectTimeout:  # never reached Google, so nothing was used
            raise GeminiError(OFFLINE) from None
        except requests.Timeout:
            self.usage.count(model)
            raise _TryNextModel("Gemini took too long to answer. Try again.", 600) from None
        except requests.RequestException:
            raise GeminiError(OFFLINE) from None

        if response.status_code != 200:
            if thinking and self._refuses_thinking(response):
                self._no_thinking.add(model)
                return self._call(model, system, prompt, schema)
            self._raise_problem(model, response)
        self.usage.count(model)
        return _parsed_reply(response)

    @staticmethod
    def _refuses_thinking(response: requests.Response) -> bool:
        status, detail = response.status_code, _error_message(response).lower()
        other_problem = status in (401, 404, 429) or status >= 500 or "api key" in detail
        return not other_problem and "thinking" in detail

    def _raise_problem(self, model: str, response: requests.Response) -> None:
        """Google said no: stop here, or let ``ask`` try the next model."""
        status, detail = response.status_code, _error_message(response).lower()
        if status == 429:
            daily, limit = _daily_limit(response)
            if daily:
                self.usage.mark_used_up(model, limit)
            raise _TryNextModel("", _pause_asked_for(response))
        if status == 404:
            raise _TryNextModel(f"Gemini does not know the model '{model}'.", 24 * 3600)
        if status >= 500:
            raise _TryNextModel("Gemini is overloaded right now. Try again.", 120)
        if status == 401 or "api key" in detail:
            raise GeminiError(BAD_KEY, "key")
        if "location" in detail:  # the same for every model
            raise GeminiError(_refusal(response))
        raise _TryNextModel(_refusal(response), 600)


class _TryNextModel(Exception):
    """This model can't answer now. ``pause``: how many seconds to leave it alone."""

    def __init__(self, message: str, pause: float) -> None:
        super().__init__(message)
        self.pause = pause


def _writes_texts(model: dict) -> bool:
    """Whether a model in Google's list could do this add-on's work."""
    name = model["name"].removeprefix("models/")
    return (
        name.startswith(("gemini-", "gemma-"))
        and bool(model.get("thinking"))  # the ones for sound, music and agents mostly don't
        and "generateContent" in model.get("supportedGenerationMethods", [])
        and not any(job in name for job in OTHER_JOBS)
    )


def _parsed_reply(response: requests.Response) -> dict:
    try:
        parts = response.json()["candidates"][0]["content"]["parts"]
        texts = [part.get("text", "") for part in parts if not part.get("thought")]
        reply = json.loads("".join(texts))
    except (KeyError, IndexError, TypeError, ValueError):
        raise _TryNextModel("Gemini sent an incomplete answer. Try again.", 0) from None
    if not isinstance(reply, dict):
        raise _TryNextModel("Gemini sent an unexpected answer. Try again.", 0)
    return reply


def _pause_asked_for(response: requests.Response) -> float:
    """How many seconds Google says to wait after too many requests."""
    found = re.search(r'"retryDelay":\s*"(\d+(?:\.\d+)?)s"', response.text)
    return min(float(found[1]) + 1, LONGEST_PAUSE) if found else PAUSE


def _daily_limit(response: requests.Response) -> tuple[bool, int | None]:
    """Whether a 429 means the daily limit was hit, and the number Google gives for it."""
    if "perday" not in response.text.lower():
        return False, None
    found = re.search(
        r'"quotaId":\s*"[^"]*RequestsPerDay[^"]*"(?:(?!"quotaId")[\s\S])*?"quotaValue":\s*"?(\d+)',
        response.text,
    )
    if found:
        return True, int(found[1])
    return True, 0 if re.search(r"limit: 0\b", response.text) else None


def _refusal(response: requests.Response) -> str:
    """Why Google said no. Not every refusal means that the key is wrong."""
    status, detail = response.status_code, _error_message(response)
    if status == 401 or "api key" in detail.lower() or detail == UNKNOWN:
        return BAD_KEY if status in (400, 401, 403) else f"Google error {status}."
    return f"Google refused: {detail}"


def _error_message(response: requests.Response) -> str:
    try:
        return str(response.json()["error"]["message"])[:300]
    except (ValueError, KeyError, TypeError):
        return UNKNOWN
