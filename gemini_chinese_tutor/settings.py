"""Reading and writing this add-on's config."""

from __future__ import annotations

from aqt import mw

ADDON = __name__.split(".")[0]


def get(name: str):
    return (mw.addonManager.getConfig(ADDON) or {}).get(name)


def put(name: str, value) -> None:
    conf = mw.addonManager.getConfig(ADDON) or {}
    conf[name] = value
    mw.addonManager.writeConfig(ADDON, conf)
