"""The new words under the model answer, and the cards you may already have for them."""

from __future__ import annotations

from aqt import mw

from ..collection.new_word_cards import NewWordCards
from ..collection.owned_card import OwnedCard
from ..collection.owned_card_finder import OwnedCardFinder
from ..collection.vocabulary import Vocabulary
from ..mandarin.er_ending import ErEnding
from ..mandarin.mandarin import Mandarin


class NewWordList:
    """Describes each new word for the page."""

    def __init__(
        self, mandarin: Mandarin, card_finder: OwnedCardFinder, new_word_cards: NewWordCards
    ) -> None:
        self._mandarin = mandarin
        self._card_finder = card_finder
        self._new_word_cards = new_word_cards
        self._owned_cards: dict[str, list[OwnedCard]] = {}  # your cards for the words on show
        self._collection_changed_at = 0  # when your collection had last changed by then

    def forget_cards(self) -> None:
        """Look for your cards again next time."""
        self._owned_cards.clear()

    def describe(self, passage: dict, vocabulary: Vocabulary) -> list[dict]:
        """Each word you haven't studied once, read as it is where it first stands alone."""
        sentence = self._mandarin.cleaner.clean(passage["chinese"])
        first_places: dict[str, int] = {}
        for start, end in vocabulary.new_spans(sentence):
            first_places.setdefault(sentence[start:end], start)
        return [
            {"word": word, "readings": self._describe_readings(passage, sentence, word, start)}
            for word, start in first_places.items()
        ]

    def find_reading(
        self, passage: dict | None, vocabulary: Vocabulary, word: str, pinyin: str
    ) -> dict | None:
        """What the panel shows for this reading of a new word."""
        if not passage or word not in passage["chinese"]:
            return None
        readings = [
            reading
            for new_word in self.describe(passage, vocabulary)
            if new_word["word"] == word
            for reading in new_word["readings"]
        ]
        return next((reading for reading in readings if reading["pinyin"] == pinyin), None)

    def _describe_readings(
        self, passage: dict, sentence: str, word: str, start: int
    ) -> list[dict]:
        """The word's readings, and the card you may already have for each."""
        likely = self._mandarin.lookup.look_up_word(
            sentence, word, passage.get("readings", []), start
        )
        readings = [likely]
        if not likely["sure"]:  # a guess: give the other readings too
            readings += likely["others"]
        owned_cards = self._cards_for(word, likely)
        added = passage.get("added", [])
        described = []
        for reading in readings:
            pinyin, is_likely = reading["pinyin"], reading is likely
            owned = OwnedCard.for_reading(owned_cards, pinyin, is_likely)
            was_added = f"{word} {pinyin}" in added or (is_likely and word in added)
            described.append(
                {
                    "pinyin": pinyin,
                    "meaning": reading["meaning"],
                    "added": was_added and bool(owned),  # not after Ctrl+Z
                    "mine": self._describe_card(owned) if owned else None,
                }
            )
        return described

    def _cards_for(self, word: str, likely: dict) -> list[OwnedCard]:
        """Your cards for the word. The search takes a moment, so it is remembered."""
        if self._collection_changed_at != mw.col.mod:  # your cards have changed, perhaps by an undo
            self._collection_changed_at = mw.col.mod
            self._owned_cards.clear()
        if word not in self._owned_cards:
            card = mw.reviewer.card
            near = mw.col.decks.name(card.odid or card.did) if card else ""
            readings = [reading["pinyin"] for reading in (likely, *likely["others"])]
            found = self._card_finder.find(mw.col, word, readings, near)
            if not found and (longer := ErEnding.longer_form(word)):  # a card for 一会儿 will do
                found = self._card_finder.find(mw.col, longer, [], near)
            self._owned_cards[word] = found
        return self._owned_cards[word]

    def _describe_card(self, owned: OwnedCard) -> dict:
        card_ids = list(owned.new_cards)
        return {
            "deck": owned.deck.split("::")[-1],
            "path": owned.deck.replace("::", " → "),
            "tags": list(owned.tags[:4]),
            "state": owned.state,
            "cards": card_ids,
            "first": owned.state == "new" and owned.place <= self._new_word_cards.front(card_ids),
        }
