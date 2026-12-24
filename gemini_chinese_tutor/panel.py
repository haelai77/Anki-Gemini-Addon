"""The translation panel docked beside the card during review."""

from __future__ import annotations

import html
import json
import threading
import time
from pathlib import Path

from anki.errors import SearchError
from aqt import mw
from aqt.operations.note import add_note
from aqt.qt import QDockWidget, Qt
from aqt.utils import openLink, tooltip
from aqt.webview import AnkiWebView

from . import cantonese, settings
from .compare import changes, match_fixes, same_sentence
from .dictionary import look_up, look_up_word
from .fields import Fields, choose, for_note_type, options
from .gemini import LEVELS, Gemini, GeminiError
from .hsk_level import detect
from .known_words import clean, known_set, new_spans, new_words
from .models import FILE as USAGE_FILE
from .models import BY_ID, Usage, next_reset, ordered
from .passages import Passages
from .pinyin_tools import ruby_html, strip_model_pinyin

WEB = f"/_addons/{settings.ADDON}/web"
VERDICTS = {"correct": "Correct", "minor_issues": "Nearly right", "incorrect": "Not quite"}
NOTE_TYPE = "Chinese practice word"


def _installed() -> int:
    """When the add-on's files were installed; 0 while Anki is replacing them."""
    try:
        return (Path(__file__).parent / "web" / "panel.js").stat().st_mtime_ns
    except OSError:
        return 0


RUNNING = _installed()


def plain_html(text) -> str:
    """Model text with its own pinyin removed. Meanings and pinyin are on hover."""
    return html.escape(strip_model_pinyin(str(text or "")))


class Dock(QDockWidget):
    def __init__(self, on_close) -> None:
        super().__init__("Translation practice", mw)
        self.on_close = on_close
        self.setObjectName("geminiChineseTutorPanel")
        self.setAllowedAreas(
            Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea
        )

    def closeEvent(self, event) -> None:
        super().closeEvent(event)
        self.on_close()


class PanelWeb(AnkiWebView):
    def onEsc(self) -> None:
        """Anki calls this for Esc. Hand the keyboard back to the card."""
        self.eval("document.activeElement.blur()")
        mw.reviewer.web.setFocus()


KNOWN_SECONDS = 600  # how old the list of known words may be for an automatic text
MOST_AT_ONCE = 3  # texts being written, before the next card has to wait its turn


class Panel:
    def __init__(self, on_close) -> None:
        self.dock = Dock(on_close)
        self.web = PanelWeb(self.dock, title="translation practice")
        self.web.setMinimumWidth(330)
        self.dock.setWidget(self.web)
        self.web.set_bridge_command(self._command, self)
        self.web.stdHtml(
            "", css=[f"{WEB}/panel.css"], js=[f"{WEB}/hover.js", f"{WEB}/panel.js"], context=self
        )
        mw.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.dock)
        mw.resizeDocks([self.dock], [430], Qt.Orientation.Horizontal)
        self.passages = Passages()
        self.gemini = Gemini("", [], Usage(USAGE_FILE))
        self.gemini.use_key(settings.get("api_key") or "")
        self.known: frozenset[str] = frozenset()
        self.level = self._saved_level()
        self.note_id = 0
        self.word = self.meaning = ""
        self.found: dict[int, Fields] = {}  # the add-on's guess for each note type
        self.fields: dict[int, Fields] = {}  # the same with your own choices
        self.locked = True
        self.reopen_card = 0  # card whose answer Anki is about to hide by refreshing
        self.writing: set[int] = set()  # notes that a text is being written for
        self.translating: list[dict] = []  # texts whose Cantonese version is being written
        self.prepared = 0  # the last note written ahead, so a failure is not repeated
        self.job = 0  # results of older jobs are ignored
        self._clear()
        self.refresh_known()

    @property
    def work(self) -> str:
        """What this card is waiting for: "create", "check", "key" or nothing."""
        return self.waiting or ("create" if self.note_id in self.writing else "")

    def close(self) -> None:
        self.job += 1
        self.note_id = 0  # texts still being written are saved but not shown
        mw.removeDockWidget(self.dock)
        self.web.cleanup()
        self.dock.deleteLater()

    # --- following the reviewer --------------------------------------------------

    @staticmethod
    def _saved_level() -> str:
        level = settings.get("difficulty")
        return level if level in LEVELS else "known"

    def config_edited(self) -> None:
        """Other fields or another search change which words count as studied."""
        self.level = self._saved_level()
        self._fields_changed()

    def _fields(self, note_type_id: int) -> Fields:
        note_type = mw.col.models.get(note_type_id)
        names = tuple(f["name"] for f in note_type["flds"])
        if note_type_id not in self.fields or self.fields[note_type_id].names != names:
            if note_type_id not in self.found or self.found[note_type_id].names != names:
                self.found[note_type_id] = for_note_type(mw.col, note_type)
            self.fields[note_type_id] = (
                Fields(names)
                if self._is_off(note_type_id)
                else choose(self.found[note_type_id], *self._choice(note_type_id))
            )
        return self.fields[note_type_id]

    @staticmethod
    def _choice(note_type_id: int) -> list:
        """What you chose for this note type, as ``fields.choose`` takes it."""
        choice = (settings.get("card_fields") or {}).get(str(note_type_id))
        return choice if isinstance(choice, list) and len(choice) in (2, 3) else [None, None]

    @staticmethod
    def _is_off(note_type_id: int) -> bool:
        return note_type_id in (settings.get("cards_off") or [])

    def _fields_changed(self) -> None:
        self.refresh_known()
        card = mw.reviewer.card
        if card and card.nid == self.note_id:
            word, self.meaning = self._word(card.note())
            if word != self.word:
                self.job += 1
                self.word, self.prepared = word, 0
                self._open_saved()
        self.render()

    def refresh_known(self) -> None:
        # Look again at note types without Chinese, in case you have added some since.
        self.found = {id_: fields for id_, fields in self.found.items() if fields.word}
        self.fields.clear()
        try:
            self.known = known_set(mw.col, settings.get("known_words_search"), self._fields)
        except SearchError:  # a typing mistake in the config: keep the words from before
            tooltip(
                "Anki can't read the search in “known_words_search”. Correct it in the "
                "add-on's Config window.",
                period=8000,
            )
        self.detected = detect(mw.col)
        self.known_at = time.monotonic()

    def hsk(self) -> int:
        chosen = settings.get("hsk_level")
        return (self.detected or chosen) if settings.get("hsk_auto") else chosen

    def show_card(self, card, locked: bool) -> None:
        note = card.note()
        self.locked = locked
        if note.id != self.note_id:
            self.job += 1
            self.note_id = note.id
            self.word, self.meaning = self._word(note)
            self._open_saved()
        if settings.get("write_ahead") and settings.get("api_key"):
            # Started on the question side, so it is often ready with the answer. Until then
            # the panel shows only a note. After an error it waits for "Try again".
            if self.word and not (self.passage or self.work or self.error):
                self._write(self.note_id, self.word, self.meaning, ahead=True)
            self._prepare_next(card)
        self.render()

    def _word(self, note) -> tuple[str, str]:
        """The note's Chinese word, empty if it has none, and its meaning."""
        return self._fields(note.mid).read(note.fields)

    def _saved(self, note_id: int, word: str) -> list[dict]:
        """The note's saved texts, without those written for another of its fields."""
        return [p for p in self.passages.all(note_id) if p.get("word", word) == word]

    def _prepare_next(self, card) -> None:
        """Write the next card's text while you are still on this one."""
        for queued in mw.col.sched.get_queued_cards(fetch_limit=3).cards:
            note_id = queued.card.note_id
            if note_id == card.nid:
                continue  # this card, or another card of the same word
            if note_id == self.prepared or note_id in self.writing:
                return
            word, meaning = self._word(mw.col.get_note(note_id))
            if self._saved(note_id, word) or len(self.writing) >= MOST_AT_ONCE:
                return
            if word:
                self.prepared = note_id
                self._write(note_id, word, meaning, ahead=True)
            return

    def _clear(self) -> None:
        self.passage: dict | None = None
        self.feedback: dict | None = None
        self.error: dict | None = None
        self.revealed = False
        self.waiting = ""  # "check" or "key" while waiting for Google
        self.editing_key = False
        self.key_error = ""
        self.cantonese_error = ""

    def _open(self, passage: dict) -> None:
        self._clear()
        self.passage = passage

    def _open_saved(self) -> None:
        self._clear()
        saved = self._saved(self.note_id, self.word)
        if saved:
            self.passage = saved[-1]

    # --- commands from the page --------------------------------------------------

    def _command(self, message: str):
        if not message.startswith("gct:"):
            return None
        _, name, value = message.split(":", 2)
        return getattr(self, f"_on_{name}")(json.loads(value))

    def _on_look(self, value: dict) -> dict | None:
        if value.get("cantonese"):
            return self._look_up_cantonese(str(value["text"]), int(value["index"]))
        return self.look_up(value)

    def _look_up_cantonese(self, shown: str, index: int) -> dict | None:
        """The page may show simplified characters, but the dictionary needs the original."""
        text, simple = (self.passage or {}).get("cantonese", ""), self._simple()
        at = cantonese.show(text, simple).find(shown)
        return cantonese.look_up(text[at : at + len(shown)], index, simple) if at >= 0 else None

    def look_up(self, value: dict) -> dict | None:
        info = look_up(str(value["text"]), int(value["index"]))
        if info:
            info["known"] = not new_words(info["word"], self.known)
        return info

    def _on_studio(self, page: str) -> None:
        openLink("https://aistudio.google.com/" + ("rate-limit" if page == "limits" else "apikey"))

    def _on_models(self, choice: list) -> None:
        settings.put("model_order", choice)
        self.render()

    def _models(self) -> list[dict]:
        usage = self.gemini.usage
        return [
            {
                "id": m.id,
                "name": m.name,
                "on": on,
                "off_because": "" if on else m.off_because,
                "sent": usage.today(m.id),
                "limit": usage.daily_limit(m),
                "per_minute": m.per_minute,
                "used_up": usage.used_up(m.id),
            }
            for m, on in ordered(settings.get("model_order"))
        ]

    def _on_editkey(self, editing: bool) -> None:
        self.editing_key, self.key_error = editing, ""
        self.render()

    def _on_savekey(self, key: str) -> None:
        if self.work:
            return
        if not key:
            self.key_error = "Paste your key first."
            self.render()
            return
        gemini = Gemini(key, [])

        def done(_) -> None:
            settings.put("api_key", key)
            self.editing_key, self.key_error = False, ""

        self._run("key", gemini.check_key, done)

    def _on_set(self, value: list) -> None:
        name, setting = value
        if name == "difficulty" and setting in LEVELS:
            self.level = setting
        elif name not in ("hsk_level", "sentences", "show_pinyin", "write_ahead", "cantonese"):
            return
        if name == "hsk_level":
            settings.put("hsk_auto", not setting)  # 0 means automatic
        if name != "hsk_level" or setting:
            settings.put(name, setting)
        if name == "cantonese":
            threading.Thread(target=cantonese.load, daemon=True).start()
            self._add_cantonese()
        self.render()

    def _on_fields(self, choice: list) -> None:
        """[word, meaning]: field names, or None for automatic; no meaning is ""."""
        if self.locked or not mw.reviewer.card:
            return
        note = mw.reviewer.card.note()
        if len(choice) != 2 or any(name not in (None, "", *note.keys()) for name in choice):
            return
        before = self._choice(note.mid)
        chosen = dict(settings.get("card_fields") or {})
        chosen.pop(str(note.mid), None)
        if choice != [None, None]:
            # Choosing on a card that looks Japanese or Korean says that such cards count.
            if len(before) == 3 or self._fields(note.mid).is_other_language(note.fields):
                choice = [*choice, True]
            chosen[str(note.mid)] = choice
        settings.put("card_fields", chosen)
        self._fields_changed()

    def _on_stop(self, stop: bool) -> None:
        """Stop practising this type of card, or start again."""
        if self.locked or not mw.reviewer.card:
            return
        id_ = mw.reviewer.card.note().mid
        others = [other for other in settings.get("cards_off") or [] if other != id_]
        settings.put("cards_off", [*others, id_] if stop else others)
        self._fields_changed()

    def _on_create(self, _) -> None:
        self._create(focus=True)

    def _on_reveal(self, _) -> None:
        self.revealed = True
        self._add_cantonese()
        self.render()

    def _on_cantonese(self, _) -> None:
        self._add_cantonese()
        self.render()

    def _on_check(self, answer: str) -> None:
        if not self.passage or not answer or self.work:
            return
        passage, hsk = self.passage, self.hsk()
        if same_sentence(answer, strip_model_pinyin(passage["chinese"])):
            # The model answer itself: no need to spend a request on it.
            self.error, self.feedback = None, self._feedback(answer, {"verdict": "correct"})
            self._add_cantonese()
            self.render()
            self.web.eval("gct.showVerdict()")
            return

        def done(feedback: dict) -> None:
            self.feedback = self._feedback(answer, feedback)
            self._add_cantonese()

        self._run(
            "check",
            lambda: self.gemini.feedback(passage["english"], passage["chinese"], answer, hsk),
            done,
            after="gct.showVerdict()",
        )

    def _on_add(self, word: str) -> None:
        if not self.passage or word not in self.passage["chinese"]:
            return
        passage = self.passage
        shown = self._new_word(passage["chinese"], word)  # the card says what the panel says
        note = mw.col.new_note(_note_type())
        for name, text in {
            "Hanzi": word,
            "Pinyin": shown["pinyin"],
            "Meaning": shown["meaning"],
            "Sentence": passage["chinese"],
            "SentenceMeaning": passage["english"],
        }.items():
            note[name] = html.escape(text)
        deck = mw.col.decks.id(settings.get("new_words_deck"))

        def come_back() -> None:
            if mw.reviewer.card and mw.reviewer.card.nid == self.note_id and not self.locked:
                self.reopen_card = mw.reviewer.card.id

        def done(_) -> None:
            come_back()  # again: a word added just before may have used up the first one
            passage.setdefault("added", []).append(word)
            self.passages.save()
            self.render()

        come_back()
        add_note(parent=mw, note=note, target_deck_id=deck).success(done).run_in_background()

    # --- Cantonese ---------------------------------------------------------------

    @staticmethod
    def _cantonese_on() -> bool:
        return settings.get("cantonese") in ("traditional", "simplified")

    @staticmethod
    def _simple() -> bool:
        return settings.get("cantonese") == "simplified"

    def _add_cantonese(self) -> None:
        """Write the Cantonese version of a text from before you turned Cantonese on."""
        passage = self.passage
        shown = passage and (self.revealed or self.feedback)
        if not shown or not self._cantonese_on() or passage.get("cantonese"):
            return
        if any(p is passage for p in self.translating):
            return

        def finished() -> None:
            self.translating = [p for p in self.translating if p is not passage]

        def success(text: str) -> None:
            finished()
            passage["cantonese"] = text
            self.passages.save()
            if passage is self.passage:
                self.render()

        def failure(error: Exception) -> None:
            finished()
            if passage is self.passage:
                expected = isinstance(error, GeminiError)
                self.cantonese_error = str(error) if expected else "Something went wrong."
                self.render()
            if not isinstance(error, GeminiError):
                raise error

        self.cantonese_error = ""
        self.translating.append(passage)
        self._in_background(
            lambda: cantonese.clean(
                self.gemini.cantonese(passage["english"], passage["chinese"])
            ),
            success,
            failure,
        )

    def _cantonese_state(self) -> dict | None:
        """What to show under the model answer, or None if Cantonese is off."""
        if not self._cantonese_on() or not self.passage or not (self.revealed or self.feedback):
            return None
        text = self.passage.get("cantonese", "")
        return {
            "html": cantonese.html(text, self._simple()) if text else "",
            "error": self.cantonese_error,
        }

    # --- Gemini ------------------------------------------------------------------

    def _create(self, focus: bool) -> None:
        """Write a text for this card because you asked for one."""
        if self.work or not self.word or self.locked:
            return
        self.refresh_known()
        self.error = None
        self._write(self.note_id, self.word, self.meaning, focus=focus)
        self.render()
        if focus:
            self.web.setFocus()

    def _write(
        self, note_id: int, word: str, meaning: str, *, focus: bool = False, ahead: bool = False
    ) -> None:
        """Write a text in the background. It is saved even if you have moved on by then."""
        # Scanning the collection takes a moment: don't hold up every card for it.
        if time.monotonic() - self.known_at > KNOWN_SECONDS:
            self.refresh_known()
        level, known, hsk, sentences = self.level, self.known, self.hsk(), settings.get("sentences")
        avoid = [p["english"] for p in self._saved(note_id, word)]
        too = self._cantonese_on()

        def work() -> dict:
            def write(rejected=()):
                passage = self.gemini.passage(
                    word, meaning, sorted(known), level, hsk, sentences, avoid, rejected, ahead, too
                )
                if "cantonese" in passage:
                    passage["cantonese"] = cantonese.clean(passage["cantonese"])
                return passage

            def extra(passage):
                return new_words(passage["chinese"], known | {word})

            passage = write()
            if level == "known" and (rejected := extra(passage)):
                try:
                    second = write(rejected)
                except GeminiError:
                    return passage  # still usable: the new words are marked
                if len(extra(second)) < len(rejected):
                    return second
            return passage

        def success(passage: dict) -> None:
            self.writing.discard(note_id)
            self.passages.add(note_id, {**passage, "word": word})
            if note_id == self.note_id and word != self.word:
                self.render()  # you chose another field meanwhile
            elif note_id == self.note_id:
                editing = self.editing_key
                self._open(self.passages.all(note_id)[-1])
                self.editing_key = editing
                self.render()
                if focus and not self.locked:
                    self.web.eval("gct.focusAnswer()")

        def failure(error: Exception) -> None:
            self.writing.discard(note_id)
            if note_id == self.note_id:
                self._failed("create", error)
            if not isinstance(error, GeminiError):
                raise error

        self.writing.add(note_id)
        self._in_background(work, success, failure)

    def _fail(self, where: str, title: str, text: str, fix: str = "") -> None:
        self.error = {"where": where, "title": title, "text": text, "fix": fix}
        self.render()

    def _failed(self, kind: str, error: Exception) -> None:
        expected = isinstance(error, GeminiError)
        text = str(error) if expected else "Something unexpected went wrong."
        if kind == "key":
            self.key_error = text
            self.render()
            return
        fix = error.kind if expected else ""
        if fix == "daily":
            text += (
                " You can still compare with the model answer."
                if kind == "check"
                else " Try again tomorrow."
            )
        action = "check your answer" if kind == "check" else "write a text"
        self._fail(kind, f"Couldn't {action}.", text, fix)

    def _in_background(self, work, success, failure) -> None:
        self.gemini.use_key(settings.get("api_key") or "")
        self.gemini.models = [m.id for m, on in ordered(settings.get("model_order")) if on]

        def run() -> None:
            try:
                result = work()
            except Exception as error:
                problem = error  # Python clears "error" when this block ends
                mw.taskman.run_on_main(lambda: failure(problem))
            else:
                mw.taskman.run_on_main(lambda: success(result))

        # Not Anki's own background jobs: Anki waits for those before it quits, so a slow
        # reply would keep it running, with no window, after you close it.
        threading.Thread(target=run, daemon=True).start()

    def _run(self, kind: str, work, done, after: str = "") -> None:
        """Check a key or an answer. The result is dropped if the card changed meanwhile."""
        self.job += 1
        job = self.job

        def success(result) -> None:
            if job == self.job:
                self.waiting = ""
                done(result)
                self.render()
                if after:
                    self.web.eval(after)

        def failure(error: Exception) -> None:
            if job == self.job:
                self.waiting = ""
                self._failed(kind, error)
            if not isinstance(error, GeminiError):
                raise error

        self.waiting, self.error, self.key_error = kind, None, ""
        self.render()
        self._in_background(work, success, failure)

    # --- drawing -----------------------------------------------------------------

    def render(self) -> None:
        note = ""
        card = self._card_words()
        if not self.word:
            note = "Nothing to practise on this card. Keep reviewing."
            if card and card["off"]:
                note = f"Practice is off for “{card['type']}” cards."
            elif card and card["words"] and not card["other_language"]:
                note = "Couldn't tell which word to practise on this card."
        elif self.locked and self.work == "create":
            note = "Writing a text for this card… You can keep reviewing."
        elif self.locked and self.passage:
            note = "Your text is ready. Show the answer to practise this word."
        elif self.locked:
            note = "Show the answer to practise this word."
        if _installed() != RUNNING:  # the page is new but this code is still the old one
            note = "The add-on has been updated. Restart Anki to use it."
            card = None
        has_key = bool(settings.get("api_key"))
        view = "note" if note else "practice" if has_key and not self.editing_key else "setup"
        hsk = self.hsk()
        levels = [(k, f"{v} (HSK {min(hsk + 1, 9)})" if k == "next" else v) for k, v in LEVELS.items()]
        passage = self.passage or {"english": "", "chinese": ""}
        show_model = bool(self.passage) and (self.revealed or bool(self.feedback))
        model, words, spans = strip_model_pinyin(passage["chinese"]), [], []
        if show_model:
            known = self.known | {self.word}
            spans = new_spans(model, known)
            words = [self._new_word(model, w) for w in new_words(model, known)]
            if self.feedback and same_sentence(self.feedback["answer"], model):
                show_model = False
        state = {
            "view": view,
            "note": note,
            "word": self.word,
            "card": card,
            "known": len(self.known),
            "has_key": has_key,
            "key_error": self.key_error,
            "settings": {k: settings.get(k) for k in ("sentences", "show_pinyin", "write_ahead")}
            | {"cantonese": settings.get("cantonese") if self._cantonese_on() else "off"},
            "models": self._models(),
            "own_order": bool(settings.get("model_order")),
            "resets": next_reset().strftime("%H:%M"),
            "writer": self._model_name(passage),
            "hsk": hsk,
            "hsk_auto": bool(settings.get("hsk_auto")),
            "hsk_found": bool(self.detected),
            "levels": levels,
            "level": self.level,
            "work": self.work,
            "error": self.error,
            "passage": f"{self.note_id}|{passage['english']}",
            "english": passage["english"],
            "revealed": self.revealed,
            "feedback": self.feedback,
            "model_html": ruby_html(model, new=spans) if show_model else "",
            "cantonese": self._cantonese_state(),
            "new_words": words,
        }
        self.web.eval(f"gct.render({json.dumps(state)});")

    def _card_words(self) -> dict | None:
        """The words to choose from on this card. Nothing while its answer is hidden."""
        card = mw.reviewer.card
        if self.locked or not card:
            return None
        note = card.note()
        chosen = self._choice(note.mid)
        fields = self._fields(note.mid)
        words, meanings = options(fields, note.fields)
        return {
            "id": note.id,
            "type": note.note_type()["name"],
            "words": words,
            "meanings": [[name, text[:80], used] for name, text, used in meanings],
            "off": self._is_off(note.mid),
            "other_language": fields.is_other_language(note.fields),
            "yours": chosen != [None, None],
            "chosen": chosen,
        }

    @staticmethod
    def _model_name(made: dict) -> str:
        """Which model wrote this text or feedback; empty if none or not recorded."""
        id_ = made.get("model", "")
        return BY_ID[id_].name if id_ in BY_ID else id_

    def _new_word(self, sentence: str, word: str) -> dict:
        info = look_up_word(sentence, word)
        pinyin = info["pinyin"]
        if not info["sure"] and info["others"]:  # a guess: give the other reading too
            pinyin += f" (or {info['others'][0]['pinyin']})"
        return {
            "word": word,
            "pinyin": pinyin,
            "meaning": info["meaning"],
            "added": word in self.passage.get("added", []),
        }

    def _feedback(self, answer: str, raw: dict) -> dict:
        verdict = raw.get("verdict")
        if verdict not in VERDICTS:
            verdict = "minor_issues"
        corrected = strip_model_pinyin(str(raw.get("corrected") or "")).strip()
        natural = strip_model_pinyin(str(raw.get("natural") or "")).strip()
        # Punctuation doesn't count, even when Gemini lists it.
        mistakes = [
            m
            for m in raw.get("mistakes") or []
            if not same_sentence(str(m.get("wrote")), str(m.get("better")))
        ]
        fixes = [(str(m.get("wrote")), str(m.get("better"))) for m in mistakes]
        kept = match_fixes(answer, corrected, fixes, strip_model_pinyin(self.passage["chinese"]))
        nothing_left = same_sentence(kept, answer) and not mistakes
        if nothing_left and (raw.get("mistakes") or not same_sentence(kept, corrected)):
            verdict = "correct"
        elif verdict == "correct" and mistakes:
            verdict = "minor_issues"  # never call it correct and hide what Gemini listed
        corrected = kept
        show_corrected = verdict != "correct" and corrected and not same_sentence(corrected, answer)
        new, dropped = changes(answer, corrected)
        seen = (corrected, answer, self.passage["chinese"])
        return {
            "answer": answer,
            "verdict": verdict,
            "marker": self._model_name(raw),
            "label": VERDICTS[verdict],
            "corrected_html": ruby_html(corrected, dropped, changed=new)
            if show_corrected
            else "",
            "natural_html": ruby_html(natural)
            if natural and not any(same_sentence(natural, s) for s in seen)
            else "",
            "mistakes": [
                {f"{k}_html": plain_html(m.get(k)) for k in ("wrote", "better", "why")}
                for m in (mistakes if verdict != "correct" else [])
            ],
            "tip_html": plain_html(raw.get("tip")),
            "unexplained": verdict != "correct" and not mistakes and not show_corrected,
        }


def _note_type():
    found = mw.col.models.by_name(NOTE_TYPE)
    if found:
        return found
    models = mw.col.models
    new = models.new(NOTE_TYPE)
    for name in ("Hanzi", "Pinyin", "Meaning", "Sentence", "SentenceMeaning"):
        models.add_field(new, models.new_field(name))
    template = models.new_template("Hanzi → meaning")
    template["qfmt"] = "<div class=zh>{{Hanzi}}</div>"
    template["afmt"] = (
        "{{FrontSide}}<hr id=answer>{{Pinyin}}<br>{{Meaning}}"
        "<p class=s>{{Sentence}}<br><small>{{SentenceMeaning}}</small></p>"
    )
    models.add_template(new, template)
    new["css"] = (
        ".card { font-size: 20px; text-align: center; }\n"
        ".zh { font-size: 52px; }\n.s { font-size: 24px; margin-top: 28px; }"
    )
    models.add(new)
    return models.by_name(NOTE_TYPE)
