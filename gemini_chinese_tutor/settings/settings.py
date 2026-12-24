"""Reading and writing this add-on's config."""

from __future__ import annotations

from aqt import mw


class Settings:
    """Your settings, by the names in config.json. Anki stores them."""

    # The add-on's folder. AnkiWeb gives it a number for a name, so never write the name out.
    ADDON = __name__.split(".")[0]
    WEB = f"/_addons/{ADDON}/web"  # where the panel's page and the cards find the scripts

    def get(self, name: str):
        return (mw.addonManager.getConfig(self.ADDON) or {}).get(name)

    def put(self, name: str, value) -> None:
        config = mw.addonManager.getConfig(self.ADDON) or {}
        config[name] = value
        mw.addonManager.writeConfig(self.ADDON, config)

    @property
    def cantonese_on(self) -> bool:
        return self.get("cantonese") in ("traditional", "simplified")

    @property
    def cantonese_simplified(self) -> bool:
        """Whether Cantonese is shown in simplified characters."""
        return self.get("cantonese") == "simplified"
