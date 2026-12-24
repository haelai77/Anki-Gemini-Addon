# collection

Everything that is read from your Anki collection, and the few things that are added to it.

| File | Class | Job |
| --- | --- | --- |
| `field_detector.py` | `FieldDetector` | Guesses which fields hold the Chinese word and its meaning |
| `card_fields.py` | `CardFields` | The fields of one note type, and reading a note with them |
| `field_text_reader.py` | `FieldTextReader` | Gets the word or the translation out of one field's text |
| `note_type_fields.py` | `NoteTypeFields` | Remembers the fields of each note type, and your own choices |
| `learner.py` | `Learner` | You: the words you know and your HSK level |
| `studied_word.py` | `StudiedWord` | A word you have reviewed, and how to find them all |
| `vocabulary.py` | `Vocabulary` | The words you know, and which words of a text are new |
| `hsk_level_detector.py` | `HskLevelDetector` | Works out your level from tags and deck names |
| `owned_card_finder.py` | `OwnedCardFinder` | Finds the cards you already have for a word |
| `owned_card.py` | `OwnedCard` | One of those cards |
| `new_card_queue.py` | `NewCardQueue` | Which position is the front of a deck's new cards |
| `new_word_cards.py` | `NewWordCards` | Adds a card for a new word, or moves one to the front |

`learner.py`, `new_word_cards.py` and `note_type_fields.py` need Anki. The others don't, so they can be
tested without it. Where they need a collection, it is passed to them.

## Connections

It uses [`mandarin`](../mandarin/README.md) to tell words, pinyin and meanings apart, and
[`settings`](../settings/README.md) for your choices. `panel` uses it.

## Where to start

- **The wrong field is picked.** Start with `guess` in `field_detector.py`, and add the card's layout to
  `tests/collection/test_field_detector.py`.
- **A word is wrongly marked as new.** See `is_known` in `vocabulary.py`.
- **Count only words you know well.** Change `counts_as_known` in `studied_word.py`.
