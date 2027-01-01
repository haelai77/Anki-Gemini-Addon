"""Connects the panel, the card hover and the menu to Anki."""

from __future__ import annotations

import json
import threading

from aqt import gui_hooks, mw
from aqt.qt import QAction, QTimer
from aqt.reviewer import Reviewer

from .cantonese.cantonese import Cantonese
from .mandarin.mandarin import Mandarin
from .panel.panel_shortcut import PanelShortcut
from .panel.tutor_panel import TutorPanel
from .settings.install_count import InstallCount
from .settings.settings import Settings


class Addon:
    """The whole add-on. Anki tells it what happens, and it passes that on to the panel."""

    def __init__(self) -> None:
        self.settings = Settings()
        self.mandarin = Mandarin()
        self.cantonese = Cantonese(self.mandarin.cedict)
        self.panel: TutorPanel | None = None  # made when it is first needed
        self.menu_item: QAction | None = None
        self.shortcut: PanelShortcut | None = None

    def start(self) -> None:
        mw.addonManager.setWebExports(__name__, r"web/.*\.(js|css)")
        mw.addonManager.setConfigUpdatedAction(__name__, self._config_edited)
        self._add_menu_item()

        gui_hooks.reviewer_did_show_question.append(lambda card: self._show(card, locked=True))
        gui_hooks.reviewer_did_show_answer.append(lambda card: self._show(card, locked=False))
        gui_hooks.state_did_change.append(self._state_changed)
        gui_hooks.reviewer_did_answer_card.append(self._graded)
        gui_hooks.state_shortcuts_will_change.append(self._add_shortcut)
        gui_hooks.webview_will_set_content.append(self._add_hover)
        gui_hooks.webview_did_receive_js_message.append(self._card_message)
        gui_hooks.profile_did_open.append(
            lambda: mw.taskman.run_in_background(self._load_dictionaries)
        )
        gui_hooks.profile_did_open.append(self._count_install)
        gui_hooks.profile_will_close.append(self._profile_closing)

    def _add_menu_item(self) -> None:
        self.menu_item = QAction("Translation panel", mw)
        self.menu_item.setCheckable(True)
        self.menu_item.setChecked(bool(self.settings.get("panel_open")))
        self.shortcut = PanelShortcut(self.menu_item, self.settings)
        self.menu_item.toggled.connect(self._toggled)
        mw.form.menuTools.addAction(self.menu_item)

    def _load_dictionaries(self) -> None:
        """They take a second or two, so load them before the first card needs them."""
        self.mandarin.load()
        if self.settings.cantonese_on:
            self.cantonese.load()

    def _count_install(self) -> None:
        """Not one of Anki's background jobs: Anki waits for those before it quits."""
        threading.Thread(target=InstallCount.count_once, daemon=True).start()

    # --- the panel ---------------------------------------------------------------

    def _ensure_panel(self) -> TutorPanel:
        if self.panel is None:
            self.panel = TutorPanel(
                self.mandarin,
                self.cantonese,
                self.settings,
                self.shortcut,
                on_close=lambda: self.menu_item.setChecked(False),
            )
        return self.panel

    def _toggled(self, on: bool) -> None:
        self.settings.put("panel_open", on)
        if not on:
            if self.panel:
                self.panel.dock.put_away()
        elif mw.state == "review" and mw.reviewer.card:
            self._show(mw.reviewer.card, locked=mw.reviewer.state != "answer")

    def _config_edited(self, _) -> None:
        self.shortcut.apply()
        if self.panel:
            self.panel.config_edited()

    def _profile_closing(self) -> None:
        if self.panel:
            self.panel.close()
            self.panel = None

    # --- reviewing ---------------------------------------------------------------

    def _show(self, card, locked: bool) -> None:
        hover = not locked and bool(self.settings.get("hover_on_cards"))
        mw.reviewer.web.eval(
            f"if (window.gctHover) {{ gctHover.hide(); gctHover.enabled = {json.dumps(hover)}; }}"
        )
        if self.menu_item.isChecked():
            panel = self._ensure_panel()
            if locked and panel.reopen_card == card.id:
                # Adding a word made Anki reload this card, sometimes twice: go back to its
                # answer. Leave the panel as it is, so it keeps its place.
                QTimer.singleShot(0, self._reopen_answer)
                return
            panel.reopen_card = 0
            panel.show_card(card, locked)
            panel.dock.bring()

    def _reopen_answer(self) -> None:
        card = mw.reviewer.card
        if self.panel and card and self.panel.reopen_card == card.id:
            if mw.reviewer.state == "question":
                mw.reviewer._showAnswer()

    def _graded(self, *_) -> None:
        if self.panel:
            self.panel.reopen_card = 0

    def _state_changed(self, new: str, _old: str) -> None:
        if self.panel and new != "review":
            self.panel.dock.put_away()

    def _add_shortcut(self, state: str, shortcuts: list) -> None:
        """Ctrl+Enter presses the panel's blue button, even while the card has focus."""
        if state == "review":
            shortcuts.append(("Ctrl+Return", self._press_primary))

    def _press_primary(self) -> None:
        if self.panel and self.menu_item.isChecked():
            self.panel.web.eval("gct.primary()")

    # --- pointing at words on a card ---------------------------------------------

    def _add_hover(self, content, context) -> None:
        if isinstance(context, Reviewer):
            content.js.append(f"{self.settings.WEB}/hover.js")

    def _card_message(self, handled, message: str, context):
        if isinstance(context, Reviewer) and message.startswith("gct:look:"):
            value = json.loads(message.removeprefix("gct:look:"))
            return True, self._ensure_panel().look_up(value)
        return handled
