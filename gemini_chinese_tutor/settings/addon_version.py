"""Which version this is, and which one is the newest."""

from __future__ import annotations

import json
import re
from pathlib import Path

import requests

HOME = "https://github.com/haelai77/Anki-Gemini-Addon"
NEWEST = "https://raw.githubusercontent.com/haelai77/Anki-Gemini-Addon/main/gemini_chinese_tutor/manifest.json"


class AddonVersion:
    """Versions are written as "1.2.0". ``build.py`` puts the right one in manifest.json."""

    PACKAGE = f"{HOME}/raw/main/gemini_chinese_tutor.ankiaddon"

    @staticmethod
    def installed() -> str:
        """Nothing if the file is missing."""
        try:
            text = (Path(__file__).parents[1] / "manifest.json").read_text(encoding="utf-8")
            return str(json.loads(text).get("human_version", ""))
        except (OSError, ValueError):
            return ""

    @staticmethod
    def newest() -> str:
        """Asks GitHub. Raises an error if that fails."""
        reply = requests.get(NEWEST, timeout=15)
        reply.raise_for_status()
        version = str(reply.json()["human_version"])
        if not re.fullmatch(r"\d+\.\d+\.\d+", version):
            raise ValueError(f"not a version: {version}")
        return version

    @staticmethod
    def is_newer(version: str, than: str) -> bool:
        def numbers(text: str) -> list[int]:
            return [int(number) for number in re.findall(r"\d+", text)]

        return numbers(version) > numbers(than)
