"""Reading and writing this add-on's config."""

from __future__ import annotations

from aqt import mw

LANGUAGES = ("mandarin", "cantonese", "both")  # what you can practise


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
    def cantonese_first(self) -> bool:
        """You practise Cantonese, and only see Mandarin as well."""
        return self.cantonese_on and bool(self.get("cantonese_first"))

    @property
    def practising(self) -> str:
        """One of ``LANGUAGES``."""
        if not self.cantonese_on:
            return "mandarin"
        return "cantonese" if self.cantonese_first else "both"

    def practise(self, language: str) -> None:
        """Kept as two settings, so that whoever had Cantonese on before there was a choice has both."""
        self.put("cantonese_first", language == "cantonese")
        if language == "mandarin":
            self.put("cantonese", "off")
        elif not self.cantonese_on:
            self.put("cantonese", "traditional")

    @property
    def cantonese_simplified(self) -> bool:
        """Whether Cantonese is shown in simplified characters."""
        return self.get("cantonese") == "simplified"
