"""A collection for the tests, without Anki."""

import sqlite3
import unittest
from types import SimpleNamespace

from gemini_chinese_tutor.collection.new_card_queue import BY_DECK

HSK4, HSK6, OLD = "HSK::3.0::HSK 4", "HSK::3.0::HSK 6", "Archive::HSK4"

# Notes: their fields, tags and cards. A card is its deck, type, queue and place.
FALL = (["落", "luò", "to fall"], "HSK4", [(HSK4, 0, 0, 40)])
LEAVE = (["<b>落</b>", "là", "to leave behind"], "HSK6", [(HSK6, 0, 0, 90)])


class FakeCollection:
    """Just enough of Anki's collection: notes, cards and deck names."""

    def __init__(self, notes):
        db = sqlite3.connect(":memory:")
        db.execute("create table notes (id, mid, tags, flds)")
        db.execute("create table cards (id integer primary key, nid, did, odid, type, queue, due, odue)")
        names = {}
        for nid, (fields, tags, cards) in enumerate(notes, 1):
            db.execute("insert into notes values (?, 1, ?, ?)", (nid, f" {tags} ", "\x1f".join(fields)))
            for deck, type_, queue, due in cards:
                did = names.setdefault(deck, len(names) + 1)
                db.execute(
                    "insert into cards (nid, did, odid, type, queue, due, odue) "
                    "values (?, ?, 0, ?, ?, ?, 0)",
                    (nid, did, type_, queue, due),
                )
        unittest.addModuleCleanup(db.close)
        self.db = SimpleNamespace(
            all=lambda sql, *a: db.execute(sql, a).fetchall(),
            scalar=lambda sql, *a: db.execute(sql, a).fetchone()[0],
        )
        self.gather = BY_DECK
        self.decks = SimpleNamespace(
            name={v: k for k, v in names.items()}.get,
            config_dict_for_deck_id=lambda _: {"newGatherPriority": self.gather},
        )
