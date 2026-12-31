"""Which version this is, and which one is the newest."""

from __future__ import annotations

import json
import re
from pathlib import Path

import requests

HOME = "https://github.com/haelai77/Anki-Gemini-Addon"
# The same file twice. The first allows 60 requests an hour from one internet address. Some networks
# keep dropping connections to the second.
NEWEST = (
    "https://api.github.com/repos/haelai77/Anki-Gemini-Addon/contents/gemini_chinese_tutor/manifest.json",
    "https://raw.githubusercontent.com/haelai77/Anki-Gemini-Addon/main/gemini_chinese_tutor/manifest.json",
)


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
        reply = AddonVersion._ask(NEWEST[0]) or AddonVersion._ask(NEWEST[1])
        if not reply:
            raise ConnectionError("GitHub didn't answer")
        version = str(reply.json()["human_version"])
        if not re.fullmatch(r"\d+\.\d+\.\d+", version):
            raise ValueError(f"not a version: {version}")
        return version

    @staticmethod
    def _ask(address: str) -> requests.Response | None:
        """Nothing if there is no good answer."""
        try:
            reply = requests.get(address, headers={"Accept": "application/vnd.github.raw+json"}, timeout=10)
        except requests.RequestException:
            return None
        return reply if reply.ok else None

    @staticmethod
    def is_newer(version: str, than: str) -> bool:
        def numbers(text: str) -> list[int]:
            return [int(number) for number in re.findall(r"\d+", text)]

        return numbers(version) > numbers(than)
