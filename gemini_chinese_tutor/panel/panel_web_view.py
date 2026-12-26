"""The web page inside the panel."""

from __future__ import annotations

from aqt import mw
from aqt.qt import QWebEngineSettings
from aqt.webview import AnkiWebView


class PanelWebView(AnkiWebView):
    """Anki's own web view, except for sound and the Esc key."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        # A sound comes some time after your click, when the page may have been drawn again.
        no_click = QWebEngineSettings.WebAttribute.PlaybackRequiresUserGesture
        self.settings().setAttribute(no_click, False)

    def onEsc(self) -> None:
        """Anki calls this for Esc. Hand the keyboard back to the card."""
        self.eval("document.activeElement.blur()")
        mw.reviewer.web.setFocus()
