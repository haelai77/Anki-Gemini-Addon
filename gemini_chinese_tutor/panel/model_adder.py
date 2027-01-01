"""Adds another of Google's models to your list."""

from __future__ import annotations

from collections.abc import Callable

from ..gemini.gemini_client import GeminiClient
from ..gemini.gemini_error import GeminiError
from ..gemini.gemini_model import GeminiModel
from ..settings.settings import Settings
from .background_tasks import BackgroundTasks


class ModelAdder:
    """Google's list changes often and doesn't say what a model is good at. So this only asks for it
    when you want to choose, and tries the model you chose before it is added."""

    def __init__(
        self,
        client: GeminiClient,
        tasks: BackgroundTasks,
        settings: Settings,
        on_change: Callable,
    ) -> None:
        self._client = client
        self._tasks = tasks
        self._settings = settings
        self._on_change = on_change
        self._state = ""  # then "looking", "choose", and "trying"
        self._offered: list[str] = []
        self._note = ""  # how it went

    def to_page(self) -> dict:
        have = {model.id for model, _ in self._order()}
        return {
            "state": self._state,
            "offered": [[id_, GeminiModel.name_of(id_)] for id_ in self._offered if id_ not in have],
            "note": self._note,
        }

    def look(self) -> None:
        """Get Google's list."""

        def found(offered: list[str]) -> None:
            self._offered = offered[::-1]  # Google has its newest at the end
            self._set("choose")

        if self._state != "looking":
            self._set("looking")
            self._tasks.run(self._client.offered_models, found, lambda error: self._failed("", error))

    def add(self, id_: str) -> None:
        """Try it, and put it at the end of your list if it works."""
        name = GeminiModel.name_of(id_)

        def works(_) -> None:
            order = [[model.id, on] for model, on in self._order() if model.id != id_]
            self._settings.put("model_order", [*order, [id_, True]])
            self._set("choose", f"{name} works, and is now at the end of your list.")

        def failed(error: Exception) -> None:
            self._failed("choose", error, f"{name} wasn't added. ")

        if self._state == "choose" and id_ in self._offered:
            self._set("trying", f"Trying {name}…")
            self._tasks.run(lambda: self._client.try_model(id_), works, failed)

    def _order(self) -> list[tuple[GeminiModel, bool]]:
        return GeminiModel.in_order(self._settings.get("model_order"))

    def _failed(self, state: str, error: Exception, start: str = "") -> None:
        expected = isinstance(error, GeminiError)
        self._set(state, start + (str(error) if expected else "Something unexpected went wrong."))
        if not expected:
            raise error

    def _set(self, state: str, note: str = "") -> None:
        self._state, self._note = state, note
        self._on_change()
