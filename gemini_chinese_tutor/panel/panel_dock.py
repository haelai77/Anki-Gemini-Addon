"""The window part that holds the panel."""

from __future__ import annotations

from collections.abc import Callable

from aqt import mw
from aqt.qt import QDockWidget, QGuiApplication, QRect, Qt, QTimer

from ..settings.settings import Settings

AREAS = {
    "left": Qt.DockWidgetArea.LeftDockWidgetArea,
    "right": Qt.DockWidgetArea.RightDockWidgetArea,
}

WIDTH = 430  # until you change it
USABLE = 250  # pixels: a panel that is less high than this is no use
SIDES = ("auto", *AREAS, "window")


class PanelDock(QDockWidget):
    """Sits beside the card or in its own window, and remembers where you put it.

    Other add-ons have panels too. Until you choose a side, this one goes where there is room."""

    def __init__(self, settings: Settings, on_close: Callable, on_moved: Callable) -> None:
        super().__init__("Translation practice", mw)
        self._settings = settings
        self._on_close = on_close
        self._on_moved = on_moved
        self.place = ""  # "left", "right" or "window", once it has been shown
        self._width = 0  # beside the card, if you changed it
        self.setObjectName("geminiChineseTutorPanel")
        self.setAllowedAreas(AREAS["left"] | AREAS["right"])
        # Qt also sends these while you drag, so look when that is over.
        self._look = QTimer(self, singleShot=True, interval=300)
        self._look.timeout.connect(self._see_where_it_is)
        self.topLevelChanged.connect(lambda _: self._look.start())
        self.dockLocationChanged.connect(lambda _: self._look.start())

    @property
    def _wanted(self) -> str:
        side = self._settings.get("panel_side")
        return side if side in SIDES else "auto"

    @property
    def _wanted_width(self) -> int:
        width = self._settings.get("panel_width")
        return width if isinstance(width, int) and width > 0 else WIDTH

    def bring(self) -> None:
        """Show it, if it isn't showing already."""
        if not self.isHidden():
            self._make_room()  # another panel may have opened since
            return
        if self._wanted != self.place:  # with "auto", other panels may have come or gone
            self.put_in_place()
        self.show()
        self.raise_()  # if it shares its place with another panel, as tabs

    def remove(self) -> None:
        self.put_away()
        self.place = ""  # so that leaving Anki's window doesn't count as moving it
        mw.removeDockWidget(self)

    def settings_edited(self) -> None:
        """Follow the side in the settings, if it is another one now."""
        if not self.isHidden() and self._wanted not in ("auto", self.place):
            self.remember()
            self.put_in_place()

    def put_away(self) -> None:
        self.remember()
        self.hide()

    def put_in_place(self) -> None:
        """Move it to where you want it, and show it."""
        others = self._other_panels()
        if self._wanted == "auto":
            # On the right, but on the left if only that is free.
            self.place = "left" if "right" in others and "left" not in others else "right"
        else:
            self.place = self._wanted
        if self.place == "window":
            if not mw.dockWidgetArea(self) & (AREAS["left"] | AREAS["right"]):
                mw.addDockWidget(AREAS["right"], self)
            self.setFloating(True)
            self.setGeometry(self._window())
            self.show()
            return
        self.setFloating(False)
        mw.addDockWidget(AREAS[self.place], self)
        neighbour = others.get(self.place)
        self.show()
        if neighbour:
            self._share_with(neighbour)
        else:
            mw.resizeDocks([self], [self._wanted_width], Qt.Orientation.Horizontal)

    def remember(self) -> None:
        """Save its size, for the next time."""
        if not self.place or self.isHidden():
            return
        if self.isFloating():
            at = self.geometry()
            self._save("panel_window", [at.x(), at.y(), at.width(), at.height()])
        elif self._width:
            self._save("panel_width", self._width)

    def _save(self, name: str, size) -> None:
        if self._settings.get(name) != size:
            self._settings.put(name, size)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        # Anki's window also makes it narrower, when that gets small. Only your own dragging counts.
        if not self.isFloating() and QGuiApplication.mouseButtons() & Qt.MouseButton.LeftButton:
            self._width = self.width()

    def closeEvent(self, event) -> None:
        self.remember()
        super().closeEvent(event)
        self._on_close()

    def _see_where_it_is(self) -> None:
        """You may have dragged it."""
        if QGuiApplication.mouseButtons() & Qt.MouseButton.LeftButton:
            self._look.start()  # you still are
            return
        area = mw.dockWidgetArea(self)
        now = "window" if self.isFloating() else next((s for s in AREAS if AREAS[s] == area), "")
        if self.place and now and now != self.place:
            self.place = now
            self._settings.put("panel_side", now)
            self._on_moved()
        self._make_room()

    def _make_room(self) -> None:
        """Qt puts panels on the same side under each other, and then one of them can be tiny."""
        neighbour = self._other_panels().get(self.place)
        is_tab = bool(mw.tabifiedDockWidgets(self))
        if neighbour and not is_tab and not self.isFloating() and self.height() < USABLE:
            self._share_with(neighbour)

    def _share_with(self, neighbour: QDockWidget) -> None:
        """Take turns, as tabs, with this one in front."""
        mw.tabifyDockWidget(neighbour, self)
        self.raise_()

    def _other_panels(self) -> dict[str, QDockWidget]:
        """The panels of other add-ons beside the card, by side."""
        found = {}
        for dock in mw.findChildren(QDockWidget):
            if dock is not self and not dock.isHidden() and not dock.isFloating():
                area = mw.dockWidgetArea(dock)
                found.update({side: dock for side in AREAS if AREAS[side] == area})
        return found

    def _window(self) -> QRect:
        """Where its own window was, or over Anki if that screen is gone."""
        saved = self._settings.get("panel_window")
        if isinstance(saved, list) and len(saved) == 4 and all(isinstance(n, int) for n in saved):
            window = QRect(*saved)
            if any(s.availableGeometry().contains(window.center()) for s in QGuiApplication.screens()):
                return window
        anki = mw.frameGeometry()
        width = self._wanted_width
        return QRect(anki.right() - width - 40, anki.top() + 80, width, max(anki.height() - 160, 400))
