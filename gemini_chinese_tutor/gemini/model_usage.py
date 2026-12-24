"""Counts how much of each model's free limit is gone today."""

from __future__ import annotations

import json
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .gemini_model import GeminiModel

# Anki keeps user_files when the add-on is updated.
USAGE_FILE = Path(__file__).parents[1] / "user_files" / "usage.json"


class ModelUsage:
    """Requests this add-on sent today. Other apps on the same Google project add to theirs."""

    def __init__(self, file: Path | None = None) -> None:
        """Without a ``file`` nothing is saved."""
        self.file = file
        self._lock = threading.Lock()  # texts are written side by side
        self.limits: dict[str, int] = {}  # limits that Google stated in an error
        self.day = ""
        self.sent: dict[str, int] = {}
        self.used_up: list[str] = []
        try:
            saved = json.loads(file.read_text(encoding="utf-8")) if file else {}
            self.limits = dict(saved["limits"])
            self.day, self.sent, self.used_up = (
                saved["day"],
                dict(saved["sent"]),
                list(saved["gone"]),
            )
        except (OSError, ValueError, KeyError, TypeError):
            pass

    @staticmethod
    def next_reset(now: datetime | None = None) -> datetime:
        """When daily limits reset (midnight Pacific time), in this computer's time zone."""
        pacific = _pacific(now or datetime.now(timezone.utc))
        midnight = pacific.replace(hour=0, minute=0, second=0, microsecond=0)
        return (midnight + timedelta(days=1)).astimezone()

    def count(self, model_id: str) -> None:
        """A request was sent."""
        with self._lock:
            self._start_new_day()
            self.sent[model_id] = self.sent.get(model_id, 0) + 1
            self._save()

    def mark_used_up(self, model_id: str, limit: int | None = None) -> None:
        """Google says today's limit is reached. ``limit`` is the number it gave, if any."""
        with self._lock:
            self._start_new_day()
            if model_id not in self.used_up:
                self.used_up.append(model_id)
            if limit is not None:
                self.limits[model_id] = limit
            self._save()

    def is_used_up(self, model_id: str) -> bool:
        self._start_new_day()
        return model_id in self.used_up

    def sent_today(self, model_id: str) -> int:
        self._start_new_day()
        return self.sent.get(model_id, 0)

    def daily_limit(self, model: GeminiModel) -> int | None:
        """0 means Google gives none for free; None means not known."""
        return self.limits.get(model.id, model.daily or None)

    def clear(self) -> None:
        self.sent, self.used_up, self.limits = {}, [], {}
        self._save()

    def _start_new_day(self) -> None:
        today = _pacific(datetime.now(timezone.utc)).date().isoformat()
        if today != self.day:
            self.day, self.sent, self.used_up = today, {}, []

    def _save(self) -> None:
        if self.file:
            self.file.parent.mkdir(exist_ok=True)
            saved = {
                "day": self.day,
                "sent": self.sent,
                "gone": self.used_up,
                "limits": self.limits,
            }
            self.file.write_text(json.dumps(saved), encoding="utf-8")


def _pacific(now: datetime) -> datetime:
    # Anki's Python has no time zone data. Exact except for a few days in March and November.
    return now.astimezone(timezone(timedelta(hours=-7 if 4 <= now.month <= 10 else -8)))
