# Privacy

The add-on has no server and collects nothing. The author never sees your key, cards or answers.
It talks only to Google's Gemini API, using your key.

## What is sent to Google

| When | What |
| --- | --- |
| **You save a key** | The key, to check that it works |
| **A text is written** | The card's word and meaning, every Chinese word you have studied in Anki, your HSK level, and earlier texts for that card |
| **A Cantonese version is added to an older text**, if you turned Cantonese on | The English text and the model answer |
| **You check an answer** | The English text, the model answer, your answer and your HSK level |

**Write texts automatically** is on by default. Once you have saved a key, it sends the information in
the second row for each card you review that has no saved text yet, and for the next one, without a
click. It pauses while you go through cards quickly. You can turn it off in the panel. Hiding the panel stops it too.

Point-at-a-word lookups, pinyin and jyutping work on your computer and send nothing.

## What Google does with it

Google's [Gemini API terms](https://ai.google.dev/gemini-api/terms) apply. On free use, Google may
use what you send to improve its products, except in the UK, EEA and Switzerland. Don't type
anything private into your answers.

## What is stored on your computer

Your key, settings, texts and request counts are kept in Anki's add-ons folder. The key is not
encrypted. Words you add become normal Anki cards, so they sync to AnkiWeb if you use it.

Deleting the add-on in Anki removes everything except those cards, but the files may stay in your
Recycle Bin until you empty it. To make the key useless, delete it in
[Google AI Studio](https://aistudio.google.com/apikey).
