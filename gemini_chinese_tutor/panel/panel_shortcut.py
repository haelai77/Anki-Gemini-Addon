"""The keys that show and hide the panel."""

from __future__ import annotations

from collections.abc import Callable

from aqt import mw
from aqt.qt import (
    QAction,
    QDialog,
    QDialogButtonBox,
    QKeySequence,
    QKeySequenceEdit,
    QLabel,
    Qt,
    QShortcut,
    QVBoxLayout,
)

from ..settings.settings import Settings

FIRST = "Ctrl+Shift+G"


class PanelShortcut:
    """Gives the menu item its keys, and lets you choose others: if two add-ons use the same
    keys, Qt runs neither."""

    def __init__(self, menu_item: QAction, settings: Settings) -> None:
        self._menu_item = menu_item
        self._settings = settings
        self.apply()

    def apply(self) -> None:
        keys = self._settings.get("shortcut")
        self._menu_item.setShortcut(QKeySequence(keys if isinstance(keys, str) else ""))

    def to_page(self) -> dict:
        keys = self._menu_item.shortcut()
        return {"keys": self._name(keys), "used_by": self._used_by(keys)}

    def ask(self, on_done: Callable) -> None:
        """Let you press the keys you want."""
        dialog = QDialog(mw)
        dialog.setWindowTitle("Shortcut for the translation panel")
        edit = QKeySequenceEdit(self._menu_item.shortcut(), dialog)
        edit.setMaximumSequenceLength(1)
        edit.setClearButtonEnabled(True)
        problem = QLabel()
        problem.setWordWrap(True)
        kinds = QDialogButtonBox.StandardButton
        buttons = QDialogButtonBox(kinds.Save | kinds.Cancel | kinds.RestoreDefaults)
        layout = QVBoxLayout(dialog)
        for part in (QLabel("Click the box and press the keys you want."), edit, problem, buttons):
            layout.addWidget(part)

        def check(keys: QKeySequence) -> None:
            text = self._problem(keys)
            problem.setText(text or ("" if keys.toString() else "No shortcut: use the Tools menu."))
            buttons.button(kinds.Save).setEnabled(not text)

        def save() -> None:
            self._settings.put("shortcut", edit.keySequence().toString())
            self.apply()
            dialog.accept()
            on_done()

        edit.keySequenceChanged.connect(check)
        buttons.accepted.connect(save)
        buttons.rejected.connect(dialog.reject)
        restore = buttons.button(kinds.RestoreDefaults)
        restore.clicked.connect(lambda: edit.setKeySequence(QKeySequence(FIRST)))
        dialog.finished.connect(dialog.deleteLater)
        check(edit.keySequence())
        dialog.resize(360, 0)
        dialog.open()
        edit.setFocus()

    def _problem(self, keys: QKeySequence) -> str:
        if not keys.toString():
            return ""
        used_by = self._used_by(keys)
        if used_by:
            return f"{self._name(keys)} is already used by {used_by}. Choose other keys."
        modifiers = Qt.KeyboardModifier
        held = keys[0].keyboardModifiers()
        with_ctrl = held & (
            modifiers.ControlModifier | modifiers.AltModifier | modifiers.MetaModifier
        )
        is_f_key = Qt.Key.Key_F1 <= keys[0].key() <= Qt.Key.Key_F35
        return "" if with_ctrl or is_f_key else "Add Ctrl or Alt, or you can't type that key."

    def _used_by(self, keys: QKeySequence) -> str:
        """What else in Anki's main window has these keys, if anything."""
        if not keys.toString():
            return ""
        for action in mw.findChildren(QAction):
            if action is not self._menu_item and keys in action.shortcuts():
                return f"“{action.text().replace('&', '')}”"
        if any(keys == shortcut.key() for shortcut in mw.findChildren(QShortcut)):
            return "Anki or another add-on"
        return ""

    @staticmethod
    def _name(keys: QKeySequence) -> str:
        return keys.toString(QKeySequence.SequenceFormat.NativeText)
