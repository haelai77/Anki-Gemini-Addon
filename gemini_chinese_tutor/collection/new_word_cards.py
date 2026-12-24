"""Adds a card for a new word, or moves the one you have to the front."""

from __future__ import annotations

import html
from collections.abc import Callable, Sequence

from aqt import mw
from aqt.operations.note import add_note
from aqt.operations.scheduling import reposition_new_cards

from ..settings.settings import Settings
from .new_card_queue import NewCardQueue

NOTE_TYPE = "Chinese practice word"
NEW_WORDS_DECK = "Chinese practice words"


class NewWordCards:
    """The changes that the panel makes to your collection. Ctrl+Z undoes them."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def decks(self) -> list[str]:
        """Where new words can go. The usual deck is made when the first word is added."""
        decks = mw.col.decks.all_names_and_ids(include_filtered=False)
        chosen = self._settings.get("new_words_deck")
        return sorted({*(deck.name for deck in decks), chosen, NEW_WORDS_DECK})

    def new_note(self, word: str, reading: dict, passage: dict):
        """A note that says what the panel says about the word, with the text as its example."""
        note = mw.col.new_note(self._note_type())
        for name, text in {
            "Hanzi": word,
            "Pinyin": reading["pinyin"],
            "Meaning": reading["meaning"],
            "Sentence": passage["chinese"],
            "SentenceMeaning": passage["english"],
        }.items():
            note[name] = html.escape(text)
        return note

    def chosen_deck_id(self) -> int:
        """The deck for new words, which is made if it isn't there yet."""
        return mw.col.decks.id(self._settings.get("new_words_deck"))

    def add(self, note, deck_id: int, when_done: Callable) -> None:
        operation = add_note(parent=mw, note=note, target_deck_id=deck_id)
        operation.success(when_done).run_in_background()

    def move_to_front(self, card_ids: Sequence[int], when_done: Callable) -> None:
        """Make these the next new cards of their deck."""
        reposition_new_cards(
            parent=mw,
            card_ids=card_ids,
            starting_from=self.front(card_ids),
            step_size=1,
            randomize=False,
            shift_existing=False,
        ).success(when_done).run_in_background()

    def front(self, card_ids: Sequence[int]) -> int:
        """The position at the front of the new cards, or just after the card on screen."""
        studying = mw.reviewer.card.id if mw.reviewer.card else 0
        return NewCardQueue(mw.col).front(card_ids, studying)

    @staticmethod
    def _note_type():
        """The note type for added words, made the first time."""
        models = mw.col.models
        found = models.by_name(NOTE_TYPE)
        if found:
            return found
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
