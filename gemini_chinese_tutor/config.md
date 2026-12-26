Most of these can also be changed with the gear in the panel, or by using it.

- **api_key**: your Gemini key.
- **hsk_auto**: work out your HSK level from the tags and decks you have studied.
- **hsk_level**: your HSK level, 1 to 9, when hsk_auto is off or finds nothing.
- **sentences**: how many sentences each text has.
- **model_order**: Gemini models as `["model-id", true]` pairs, tried in order; `false` turns one off. Empty means the recommended models and order. You can add a model by its id.
- **difficulty**: `known`, `stretch`, `next` or `beyond`.
- **write_ahead**: write texts by itself, for the card you are on and the next one. Pauses while you go through cards quickly.
- **southern**: prefer the everyday wording of southern China over northern wording, for example 番茄 rather than 西红柿.
- **cantonese**: also show the model answer in Cantonese with jyutping: `off`, `traditional` or `simplified` (characters).
- **show_pinyin**, **panel_open**: panel settings.
- **hover_on_cards**: dictionary hover on your cards after the answer is shown.
- **card_fields**, **cards_off**: the choices you made with **Wrong word?** in the panel. Other cards are worked out automatically.
- **known_words_search**: an Anki search limiting which studied words count as learned. Empty means your whole collection.
- **new_words_deck**: where **Add** puts words.
