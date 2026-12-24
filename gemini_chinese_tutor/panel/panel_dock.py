"""The window part that holds the panel."""

from __future__ import annotations

from collections.abc import Callable

from aqt import mw
from aqt.qt import QDockWidget, Qt


class PanelDock(QDockWidget):
    """Sits to the left or right of the card, and says when you close it."""

    def __init__(self, on_close: Callable) -> None:
        super().__init__("Translation practice", mw)
        self.on_close = on_close
        self.setObjectName("geminiChineseTutorPanel")
        self.setAllowedAreas(
            Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea
        )

    def closeEvent(self, event) -> None:
        super().closeEvent(event)
        self.on_close()
