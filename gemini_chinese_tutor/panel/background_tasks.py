"""Runs requests to Gemini while you carry on in Anki."""

from __future__ import annotations

import threading
from collections.abc import Callable

from aqt import mw

from ..gemini.gemini_client import GeminiClient
from ..gemini.gemini_model import GeminiModel
from ..settings.settings import Settings


class BackgroundTasks:
    """Starts each task with the key and models that are in the settings at that moment."""

    def __init__(self, client: GeminiClient, settings: Settings) -> None:
        self._client = client
        self._settings = settings

    def run(self, work: Callable, success: Callable, failure: Callable) -> None:
        """Do ``work`` in the background, then call one of the others in Anki's main thread."""
        self._client.use_key(self._settings.get("api_key") or "")
        order = GeminiModel.in_order(self._settings.get("model_order"))
        self._client.models = [model.id for model, on in order if on]

        def run() -> None:
            try:
                result = work()
            except Exception as error:
                problem = error  # Python clears "error" when this block ends
                mw.taskman.run_on_main(lambda: failure(problem))
            else:
                mw.taskman.run_on_main(lambda: success(result))

        # Not Anki's own background jobs: Anki waits for those before it quits, so a slow
        # reply would keep it running, with no window, after you close it.
        threading.Thread(target=run, daemon=True).start()
