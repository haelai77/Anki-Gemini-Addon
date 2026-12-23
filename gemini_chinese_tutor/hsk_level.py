"""Works out your HSK level from the tags and deck names of the cards you have studied."""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterable

# A list such as the tag HSK4 or the deck "HSK 4" counts once you have studied this
# share of it, and at least this many words. Ignores the odd word met early.
SHARE = 0.2
WORDS = 20

# "HSK 3.0" names the exam's version, not level 3.
_LEVEL = re.compile(r"HSK[ _:\-]*([1-9])(?![\d.]\d*)", re.IGNORECASE)


def level_in(name: str) -> int | None:
    """The level a tag or deck name mentions; the last one if there are several."""
    found = _LEVEL.findall(name)
    return int(found[-1]) if found else None


def highest_level(cards: Iterable[tuple[int, Iterable[str], bool]]) -> int | None:
    """``cards`` holds (note id, names of its tags and deck, studied?)."""
    everything, studied = defaultdict(set), defaultdict(set)
    for note, names, seen in cards:
        for name in names:
            everything[name].add(note)
            if seen:
                studied[name].add(note)
    levels = [
        level_in(name)
        for name, notes in studied.items()
        if len(notes) >= max(WORDS, SHARE * len(everything[name]))
    ]
    return max(filter(None, levels), default=None)


def detect(col) -> int | None:
    """Your level, or None if no tag or deck says."""
    decks = {d.id: d.name for d in col.decks.all_names_and_ids()}
    rows = col.db.execute(
        "select n.id, n.tags, case when c.odid then c.odid else c.did end, c.type "
        "from cards c join notes n on n.id = c.nid"
    )
    return highest_level(
        (note, [*tags.split(), decks.get(deck, "")], kind != 0) for note, tags, deck, kind in rows
    )
