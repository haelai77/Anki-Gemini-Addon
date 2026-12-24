"""Connects the panel, the card hover and the menu to Anki."""

from __future__ import annotations

import json

from aqt import gui_hooks, mw
from aqt.qt import QAction, QKeySequence, QTimer
from aqt.reviewer import Reviewer

from . import cantonese, settings
from .dictionary import look_up_word
from .panel import WEB, Panel

panel: Panel | None = None
toggle: QAction | None = None


def setup() -> None:
    global toggle
    mw.addonManager.setWebExports(__name__, r"web/.*\.(js|css)")

    mw.addonManager.setConfigUpdatedAction(__name__, _config_edited)

    toggle = QAction("Translation panel", mw)
    toggle.setCheckable(True)
    toggle.setChecked(bool(settings.get("panel_open")))
    toggle.setShortcut(QKeySequence("Ctrl+Shift+G"))
    toggle.toggled.connect(_toggled)
    mw.form.menuTools.addAction(toggle)

    gui_hooks.reviewer_did_show_question.append(lambda card: _show(card, locked=True))
    gui_hooks.reviewer_did_show_answer.append(lambda card: _show(card, locked=False))
    gui_hooks.state_did_change.append(_state_changed)
    gui_hooks.reviewer_did_answer_card.append(_graded)
    gui_hooks.state_shortcuts_will_change.append(_add_shortcut)
    gui_hooks.webview_will_set_content.append(_add_hover)
    gui_hooks.webview_did_receive_js_message.append(_card_message)
    gui_hooks.profile_did_open.append(lambda: mw.taskman.run_in_background(_load_dictionaries))
    gui_hooks.profile_will_close.append(_profile_closing)


def _load_dictionaries() -> None:
    """They take a second or two, so load them before the first card needs them."""
    look_up_word("你好", "你好")
    if settings.get("cantonese") in ("traditional", "simplified"):
        cantonese.load()


def _ensure_panel() -> Panel:
    global panel
    if panel is None:
        panel = Panel(on_close=lambda: toggle.setChecked(False))
    return panel


def _show(card, locked: bool) -> None:
    hover = not locked and bool(settings.get("hover_on_cards"))
    mw.reviewer.web.eval(
        f"if (window.gctHover) {{ gctHover.hide(); gctHover.enabled = {json.dumps(hover)}; }}"
    )
    if toggle.isChecked():
        current = _ensure_panel()
        if locked and current.reopen_card == card.id:
            # Adding a word made Anki reload this card, sometimes twice: go back to its
            # answer. Leave the panel as it is, so it keeps its place.
            QTimer.singleShot(0, _reopen_answer)
            return
        current.reopen_card = 0
        current.show_card(card, locked)
        current.dock.show()


def _reopen_answer() -> None:
    if panel and mw.reviewer.card and panel.reopen_card == mw.reviewer.card.id:
        if mw.reviewer.state == "question":
            mw.reviewer._showAnswer()


def _graded(*_) -> None:
    if panel:
        panel.reopen_card = 0


def _config_edited(_) -> None:
    if panel:
        panel.config_edited()


def _toggled(on: bool) -> None:
    settings.put("panel_open", on)
    if not on:
        if panel:
            panel.dock.hide()
    elif mw.state == "review" and mw.reviewer.card:
        _show(mw.reviewer.card, locked=mw.reviewer.state != "answer")


def _add_shortcut(state: str, shortcuts: list) -> None:
    """Ctrl+Enter presses the panel's blue button, even while the card has focus."""
    if state == "review":
        shortcuts.append(("Ctrl+Return", _press_primary))


def _press_primary() -> None:
    if panel and toggle.isChecked():
        panel.web.eval("gct.primary()")


def _state_changed(new: str, _old: str) -> None:
    if panel and new != "review":
        panel.dock.hide()


def _add_hover(content, context) -> None:
    if isinstance(context, Reviewer):
        content.js.append(f"{WEB}/hover.js")


def _card_message(handled, message: str, context):
    if isinstance(context, Reviewer) and message.startswith("gct:look:"):
        return True, _ensure_panel_quietly().look_up(json.loads(message[9:]))
    return handled


def _ensure_panel_quietly() -> Panel:
    current = _ensure_panel()
    if not toggle.isChecked():
        current.dock.hide()
    return current


def _profile_closing() -> None:
    global panel
    if panel:
        panel.close()
        panel = None
