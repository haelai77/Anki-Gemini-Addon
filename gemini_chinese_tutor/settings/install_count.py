"""Counts how many times the add-on was installed."""

from __future__ import annotations

from pathlib import Path

import requests

from .addon_version import HOME


class InstallCount:
    """Downloads a file that has nothing in it that matters, because GitHub shows in public how
    often a file was downloaded. It sends nothing about you, your cards or your computer."""

    FILE = f"{HOME}/releases/download/installs/installed.txt"
    # Anki keeps user_files when the add-on is updated, so an update isn't counted again.
    COUNTED = Path(__file__).parents[1] / "user_files" / "counted.txt"

    @classmethod
    def count_once(cls) -> None:
        """Without internet, or if GitHub refuses, it tries again the next time Anki starts."""
        if cls.COUNTED.exists():
            return
        try:
            if requests.get(cls.FILE, timeout=10).ok:
                cls.COUNTED.parent.mkdir(exist_ok=True)
                cls.COUNTED.write_text("This install has been counted.\n", encoding="utf-8")
        except OSError:  # a problem with the internet is one of these too
            pass
