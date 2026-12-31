# Privacy

The add-on has no server and collects nothing. The author never sees your key, cards or answers.
It talks only to Google's Gemini API, using your key. The two exceptions are the voices for reading aloud and
the check for updates, and both only happen if you ask for them.

## What is sent to Google

| When | What |
| --- | --- |
| **You save a key** | The key, to check that it works |
| **A text is written** | The card's word and meaning, every Chinese word you have studied in Anki, your HSK level, and earlier texts for that card |
| **A Cantonese version is added to an older text**, if Cantonese is on or you answered in it | The English text and the model answer |
| **You check an answer** | The English text, the model answer, your answer and, for Mandarin, your HSK level |

**Write texts automatically** is on by default. Once you have saved a key, it sends the information in
the second row for each card you review that has no saved text yet, and for the next one, without a
click. It pauses while you go through cards quickly. You can turn it off in the panel. Hiding the panel stops it too.

Point-at-a-word lookups, pinyin, jyutping and reading aloud work on your computer and send nothing.

## The voices for reading aloud

Nothing is downloaded until you click **Download the voice**. Then its files come from Hugging Face
or GitHub, and from PyPI. These see your internet address, as any website does. They don't see your cards or texts. After
that, sentences are spoken on your computer, without internet.

## Checking for updates

Nothing is checked until you click **Check for updates**. If you installed the add-on from AnkiWeb, Anki asks AnkiWeb, as it
also does by itself about once a day. Otherwise the add-on reads the newest version number from GitHub, which sees your internet
address, as any website does.

## What Google does with it

Google's [Gemini API terms](https://ai.google.dev/gemini-api/terms) apply. On free use, Google may
use what you send to improve its products, except in the UK, EEA and Switzerland. Don't type
anything private into your answers.

## What is stored on your computer

Your key, settings, texts, your answers with their corrections, and request counts are kept in Anki's
add-ons folder. The key is not encrypted. Words you add become normal Anki cards, so they sync to AnkiWeb if you use it.

The voices, if you downloaded them, are in the folder `gemini_chinese_tutor_voice` in Anki's data folder. The
audio they have made is next to it in `gemini_chinese_tutor_audio`, up to 100 MB, unless you untick **Keep
audio**. To remove it all, click **Delete this voice** for each voice in the settings before you delete the add-on.

Deleting the add-on in Anki removes everything else except those cards, but the files may stay in your
Recycle Bin until you empty it. To make the key useless, delete it in
[Google AI Studio](https://aistudio.google.com/apikey).
