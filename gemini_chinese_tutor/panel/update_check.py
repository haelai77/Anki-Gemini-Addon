"""Looks for a newer version of the add-on when you ask for it."""

from __future__ import annotations

from collections.abc import Callable
from concurrent.futures import Future

from aqt import mw
from aqt.utils import openLink

from ..settings.addon_version import AddonVersion
from ..settings.settings import Settings


class UpdateCheck:
    """A copy from AnkiWeb is left to Anki, which can install the new version too. Anki knows
    nothing about a copy installed from a file, so for that one this asks GitHub."""

    def __init__(self, on_change: Callable) -> None:
        self._on_change = on_change
        self._state = ""  # then "checking", and "newest", "older" or "failed"
        self._newest = ""

    def to_page(self) -> dict:
        return {
            "version": AddonVersion.installed(),
            "state": self._state,
            "newest": self._newest,
        }

    def start(self) -> None:
        if Settings.ADDON.isdigit():  # its number on AnkiWeb
            mw.check_for_addon_updates(by_user=True)
        elif self._state != "checking":
            self._state = "checking"
            self._on_change()
            # Reviewing goes on meanwhile: this doesn't wait for your collection.
            mw.taskman.run_in_background(AddonVersion.newest, self._done, uses_collection=False)

    def download(self) -> None:
        openLink(AddonVersion.PACKAGE)

    def _done(self, future: Future) -> None:
        try:
            self._newest = future.result()
        except Exception:  # no internet, or an answer that makes no sense
            self._state = "failed"
        else:
            is_older = AddonVersion.is_newer(self._newest, than=AddonVersion.installed())
            self._state = "older" if is_older else "newest"
        self._on_change()
