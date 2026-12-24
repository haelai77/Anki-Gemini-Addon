"""A word you have reviewed, and how to find them all."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class StudiedWord:
    """A word with at least one reviewed card."""

    hanzi: str
    lapses: int  # times you forgot it after learning it
    interval_days: int  # Anki's longest current gap between reviews of it

    def counts_as_known(self) -> bool:
        """Decides which studied words Gemini may treat as yours.

        ``find_all`` only gives words with at least one review, so returning True
        means "seen once is enough". A stricter rule, such as an interval of 7+ days,
        gives easier texts made only of words you hold firmly.
        """
        return True

    @classmethod
    def find_all(cls, collection, search: str, fields_for: Callable) -> list[StudiedWord]:
        """Every word with a reviewed card matching ``search`` (empty = whole collection).

        ``fields_for`` gives the ``CardFields`` to read for a note type's id.
        """
        cards = collection.find_cards(f"({search}) -is:new" if search else "-is:new")
        card_ids = ",".join(map(str, cards))
        found: dict[str, StudiedWord] = {}
        rows = collection.db.execute(
            "select n.mid, n.flds, sum(c.lapses), max(c.ivl) from cards c "
            f"join notes n on n.id = c.nid where c.id in ({card_ids}) group by n.id"
        )
        for note_type_id, fields, lapses, interval in rows:
            hanzi, _ = fields_for(note_type_id).read(fields.split("\x1f"))
            if re.fullmatch(r"[\u3400-\u9fff]+", hanzi):
                earlier = found.get(hanzi)
                if not earlier or earlier.interval_days < interval:
                    found[hanzi] = cls(hanzi, lapses, max(interval, 0))
        return list(found.values())
