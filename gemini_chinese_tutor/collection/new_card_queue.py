"""The order in which Anki shows new cards."""

from __future__ import annotations

from collections.abc import Sequence

BY_DECK = 0  # Anki's usual way to gather new cards
_HOME_DECK = "case when odid then odid else did end"  # also while it is in a filtered deck


class NewCardQueue:
    """Your new cards, which Anki takes by their position."""

    def __init__(self, collection) -> None:
        self._collection = collection

    def front(self, card_ids: Sequence[int], studying: int = 0) -> int:
        """The position that puts new cards before the others in their decks.

        If the card you are ``studying`` is new too, they go just after it. Before it, Anki would
        switch to them and your answer would be gone.
        """
        database = self._collection.db
        ids = ",".join(map(str, card_ids))
        first = database.scalar(
            "select min(due) from cards where type = 0 and queue = 0 and did in "
            f"(select {_HOME_DECK} from cards where id in ({ids})) and id not in ({ids})"
        )
        position = max((first or 0) - 1, 0)
        on_screen = database.all(
            f"select due, {_HOME_DECK} from cards where id = ? and type = 0 and odid = 0", studying
        )
        if on_screen and studying not in card_ids:
            ((due, deck_id),) = on_screen
            rows = database.all(f"select {_HOME_DECK} from cards where id in ({ids})")
            if deck_id in [home for (home,) in rows] or not self._is_by_deck(deck_id):
                position = max(position, due + 1)
        return position

    def _is_by_deck(self, deck_id: int) -> bool:
        """True if Anki takes new cards deck by deck, not by position across the decks."""
        config = self._collection.decks.config_dict_for_deck_id(deck_id)
        return config.get("newGatherPriority", BY_DECK) == BY_DECK
