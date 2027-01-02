# Privacy

The add-on has no server. The author never sees your key, cards or answers. Your words and answers go only to
Google's Gemini API, using your key. Apart from that, the add-on counts each install once, and it downloads voices and
checks for updates if you ask for that.

## What is sent to Google

| When | What |
| --- | --- |
| **You save a key** | The key, to check that it works |
| **A text is written** | The card's word and meaning, or the text of all its fields if you chose **The entire card**, every Chinese word you have studied in Anki, your HSK level, and earlier texts for that card |
| **A Cantonese version is added to an older text**, if Cantonese is on or you answered in it | The English text and the model answer |
| **You click Add another model** | The key, to get Google's list of models. When you click **Add**, one short test request without your words |
| **You check an answer** | The English text, the model answer, your answer and, for Mandarin, your HSK level |

**Write texts automatically** is on by default. Once you have saved a key, it sends the information in
the second row for each card you review that has no saved text yet, or none with the number of sentences
you chose, and for the next one, without a click. It pauses while you go through cards quickly. You can turn it off in the panel. Hiding the panel stops it too.

Point-at-a-word lookups, pinyin, jyutping and reading aloud work on your computer and send nothing.

## Counting installs

The first time Anki starts with the add-on, it downloads a tiny text file from GitHub. GitHub shows how often that file
was downloaded, and that is how the author knows how many times the add-on was installed. This happens once. Updates are not
counted again.

Nothing about you, your cards or your computer is sent. GitHub sees your internet address, as any website does, but the
author can't see it.

## The voices for reading aloud

Nothing is downloaded until you click **Download the voice**. Then its files come from GitHub
or Hugging Face, and from PyPI. These see your internet address, as any website does. They don't see your cards or texts. After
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
