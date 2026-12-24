"""The web page inside the panel."""

from __future__ import annotations

from aqt import mw
from aqt.webview import AnkiWebView


class PanelWebView(AnkiWebView):
    """Anki's own web view, except for the Esc key."""

    def onEsc(self) -> None:
        """Anki calls this for Esc. Hand the keyboard back to the card."""
        self.eval("document.activeElement.blur()")
        mw.reviewer.web.setFocus()
