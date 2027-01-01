"""The Gemini models to use, and in which order."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class GeminiModel:
    """One of Google's models and its free limits."""

    id: str
    name: str
    daily: int = 0  # free requests; 0 means not known
    per_minute: int = 0
    off_because: str = ""  # why it starts unticked; shown while it is off

    @staticmethod
    def in_order(choice: list) -> list[tuple[GeminiModel, bool]]:
        """Your order as (model, on) pairs. ``choice`` is [[id, on], …]; empty = recommended,
        with the models that have an ``off_because`` unticked.

        Models added in an update go at the end; ids not listed below are kept: those are
        models you added yourself.
        """
        chosen = {str(id_): bool(on) for id_, on in choice or []}
        rest = {model.id: not model.off_because for model in MODELS if model.id not in chosen}
        return [
            (MODELS_BY_ID.get(id_) or GeminiModel(id_, GeminiModel.name_of(id_)), on)
            for id_, on in {**chosen, **rest}.items()
        ]

    @staticmethod
    def name_of(id_: str) -> str:
        """The name to show for a model. If it isn't listed below, "gemini-9-new" is Gemini 9 New."""
        if id_ in MODELS_BY_ID:
            return MODELS_BY_ID[id_].name
        # Sizes are written in capitals: "gemma-4-31b-it" is Gemma 4 31B IT.
        return " ".join(
            word.upper() if re.fullmatch(r"it|[a-z]?\d+b", word) else word[:1].upper() + word[1:]
            for word in id_.split("-")
        )


# Recommended order, from trying each one on real texts and answers in December 2026: how
# natural its Chinese was, then how fast and dependable it was. Free limits are from Google
# AI Studio, the only place Google shows them; one that Google later states in an error
# replaces the one here.
# Hydrogen starts off because another app on the same key tries it first, and 20 a day is too few
# to share. It stays at the top, so ticking it is enough if Anki gets a key of its own.
# Left out: Gemma 4 (14,400 a day, but slow, often overloaded, and its Chinese had errors)
# and 2.5 Flash-Lite (refused). Models not listed on the free plan: 4 Neon, 4 Carbon, 3.1 Pro.
MODELS = [
    GeminiModel(
        "gemini-4-hydrogen",
        "Gemini 4 Hydrogen",
        20,
        5,
        "Best Chinese in testing. Left off in case another app shares your key.",
    ),
    GeminiModel("gemini-3-flash-preview", "Gemini 3 Flash", 20, 5),
    GeminiModel("gemini-3.1-flash-lite", "Gemini 3.1 Flash-Lite", 500, 15),
    GeminiModel("gemini-3.5-flash-lite", "Gemini 3.5 Flash-Lite", 500, 15),
    GeminiModel("gemini-helium", "Gemini Helium", 20, 5),
    GeminiModel("gemini-3.6-flash", "Gemini 3.6 Flash", 20, 5, "Slow, and made a mistake in testing."),
    GeminiModel("gemini-3.8-flash", "Gemini 3.8 Flash", 20, 5, "Never answered in testing."),
]
MODELS_BY_ID = {model.id: model for model in MODELS}
