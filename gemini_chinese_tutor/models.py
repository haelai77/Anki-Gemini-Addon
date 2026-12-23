"""The Gemini models to use, in order, and how much of each one's free limit is gone."""

from __future__ import annotations

import json
import threading
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

FILE = Path(__file__).parent / "user_files" / "usage.json"


@dataclass(frozen=True)
class Model:
    id: str
    name: str
    daily: int = 0  # free requests; 0 means not known
    per_minute: int = 0
    off_because: str = ""  # why it starts unticked; shown while it is off


# Recommended order, from trying each one on real texts and answers in December 2026: how
# natural its Chinese was, then how fast and dependable it was. Free limits are from Google
# AI Studio, the only place Google shows them; one that Google later states in an error
# replaces the one here.
# Hydrogen starts off because another app on the same key tries it first, and 20 a day is too few
# to share. It stays at the top, so ticking it is enough if Anki gets a key of its own.
# Left out: Gemma 4 (14,400 a day, but slow, often overloaded, and its Chinese had errors)
# and 2.5 Flash-Lite (refused). Models not listed on the free plan: 4 Neon, 4 Carbon, 3.1 Pro.
MODELS = [
    Model(
        "gemini-4-hydrogen",
        "Gemini 4 Hydrogen",
        20,
        5,
        "Best Chinese in testing. Left off in case another app shares your key.",
    ),
    Model("gemini-3-flash-preview", "Gemini 3 Flash", 20, 5),
    Model("gemini-3.1-flash-lite", "Gemini 3.1 Flash-Lite", 500, 15),
    Model("gemini-3.5-flash-lite", "Gemini 3.5 Flash-Lite", 500, 15),
    Model("gemini-helium", "Gemini Helium", 20, 5),
    Model("gemini-3.6-flash", "Gemini 3.6 Flash", 20, 5, "Slow, and made a mistake in testing."),
    Model("gemini-3.8-flash", "Gemini 3.8 Flash", 20, 5, "Never answered in testing."),
]
BY_ID = {m.id: m for m in MODELS}


# Texts written before you ask for them leave models with fewer free requests a day alone,
# so that those are there for marking and for the texts you do ask for.
PLENTY = 100


def ordered(choice: list) -> list[tuple[Model, bool]]:
    """Your order as (model, on) pairs. ``choice`` is [[id, on], …]; empty = recommended,
    with the models that have an ``off_because`` unticked.

    Models added in an update go at the end; ids not listed above are kept, so any model
    can be added by hand in the add-on's config.
    """
    chosen = {str(id_): bool(on) for id_, on in choice or []}
    rest = {m.id: not m.off_because for m in MODELS if m.id not in chosen}
    return [(BY_ID.get(id_, Model(id_, id_)), on) for id_, on in {**chosen, **rest}.items()]


def _pacific(now: datetime) -> datetime:
    # Anki's Python has no time zone data. Exact except for a few days in March and November.
    return now.astimezone(timezone(timedelta(hours=-7 if 4 <= now.month <= 10 else -8)))


def next_reset(now: datetime | None = None) -> datetime:
    """When daily limits reset (midnight Pacific time), in this computer's time zone."""
    pacific = _pacific(now or datetime.now(timezone.utc))
    midnight = pacific.replace(hour=0, minute=0, second=0, microsecond=0)
    return (midnight + timedelta(days=1)).astimezone()


class Usage:
    """Requests this add-on sent today. Other apps on the same Google project add to theirs."""

    def __init__(self, file: Path | None = None) -> None:
        self.file = file
        self._lock = threading.Lock()  # texts are written side by side
        self.limits: dict[str, int] = {}
        self.day, self.sent, self.gone = "", {}, []
        try:
            saved = json.loads(file.read_text(encoding="utf-8")) if file else {}
            self.limits = dict(saved["limits"])
            self.day, self.sent, self.gone = saved["day"], dict(saved["sent"]), list(saved["gone"])
        except (OSError, ValueError, KeyError, TypeError):
            pass

    def _new_day(self) -> None:
        today = _pacific(datetime.now(timezone.utc)).date().isoformat()
        if today != self.day:
            self.day, self.sent, self.gone = today, {}, []

    def _save(self) -> None:
        if self.file:
            self.file.parent.mkdir(exist_ok=True)
            data = {"day": self.day, "sent": self.sent, "gone": self.gone, "limits": self.limits}
            self.file.write_text(json.dumps(data), encoding="utf-8")

    def add(self, model: str) -> None:
        with self._lock:
            self._new_day()
            self.sent[model] = self.sent.get(model, 0) + 1
            self._save()

    def use_up(self, model: str, limit: int | None = None) -> None:
        """Google says today's limit is reached. ``limit`` is the number it gave, if any."""
        with self._lock:
            self._new_day()
            if model not in self.gone:
                self.gone.append(model)
            if limit is not None:
                self.limits[model] = limit
            self._save()

    def used_up(self, model: str) -> bool:
        self._new_day()
        return model in self.gone

    def today(self, model: str) -> int:
        self._new_day()
        return self.sent.get(model, 0)

    def daily_limit(self, model: Model) -> int | None:
        """0 means Google gives none for free; None means not known."""
        return self.limits.get(model.id, model.daily or None)

    def clear(self) -> None:
        self.sent, self.gone, self.limits = {}, [], {}
        self._save()
