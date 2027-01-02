# Chinese practice with Gemini, for Anki

**More help:** [Quick guide](docs/QUICK_GUIDE.md) (one page) · [Full guide](docs/USER_GUIDE.md) (all settings,
and solutions to problems) · [Privacy](docs/PRIVACY.md) (the data that goes to Google)

This add-on helps you practise the word on your current Anki card. You translate a short English
text into Chinese. Gemini writes the text and marks your answer. **Pinyin and meanings come from
dictionaries, not from AI.**

## Before you install

- **You need cards with a Chinese word on them.** The layout of the cards is not important. The
  add-on does not use cards that have only a full sentence.
- **You need a Chinese keyboard** to type your answers. [How to add a
  keyboard](docs/USER_GUIDE.md#set-up)
- **Use simplified Chinese only.** The pinyin and meanings of traditional characters can be wrong.
- **The add-on was tested only on Windows 11 with Anki 26.11.** It can possibly work on Mac, Linux and older
  versions, but this is not tested.
- **You need your own Gemini API key.** It is free, and the panel shows you how to get it.
- **You must obey [Google's terms](https://ai.google.dev/gemini-api/terms):**
  - You must be 18 or older.
  - The terms say that the API is not for consumer use.
  - The terms limit the free use of apps in the UK, EEA and Switzerland.
  - It is not clear how the terms apply when you use your own key.

## Install

**Install the add-on from its [AnkiWeb page](https://ankiweb.net/shared/info/1820625748) to get updates automatically.**

1. In Anki, select **Tools → Add-ons → Get Add-ons…**
2. Paste this code: `1820625748`
3. Click **OK**.
4. **Restart Anki.**
5. Review a Chinese deck and show an answer. The panel opens beside the card.
6. Follow the steps in the panel to add your Gemini key.

Anki looks for new versions approximately once a day. It asks you before it installs them. An update
keeps your key, settings and saved texts.

<details>
<summary><b>Install from a file instead</b></summary>

1. Download [`gemini_chinese_tutor.ankiaddon`](https://github.com/haelai77/Anki-Gemini-Addon/raw/main/gemini_chinese_tutor.ankiaddon).
2. In Anki, select **Tools → Add-ons → Install from file…**
3. Select the file that you downloaded.
4. Restart Anki.

Anki does not update a copy that you install from a file. To update it, do these steps again with the
new file. This keeps your key, settings and saved texts.

Use only one of the two methods. If you use both, Anki has two copies of the add-on.

</details>

## Quick start

1. **Show the answer of a card.** If there is no text, click **Practise**.
2. **Translate the English into Chinese.**
3. Click **Check**.
4. **Read the corrections.**
5. To get a different text, click **New text**.

If the add-on shows the wrong word, click **Wrong word?** and select the correct field. You can also send
the entire card to Gemini. The add-on saves your choice for each type of card.

If you do not see the panel, press **Ctrl+Shift+G** during a review. You can change this shortcut and the
side of the panel in the settings.

<img src="docs/images/practice.gif" width="340" alt="Typing a Chinese answer, clicking Check, reading the corrections, pointing at words for their pinyin and meaning, and listening while each word lights up"> <img src="docs/images/options.gif" width="340" alt="Switching automatic texts off and on, choosing Both and southern Mandarin in the settings, then reading the Cantonese with jyutping and listening to it">

*The pictures show sample cards and sample replies. The moving pictures do not show the full waiting times.*

## What it does

- **It uses the words that you studied.** The add-on makes texts from the words that you reviewed in Anki.
  You can also ask for some new words, the next HSK level, or natural Chinese above the HSK levels.
- **It explains mistakes.** You see what to change and why. The add-on highlights the changes and puts a
  line through wrong characters. You can use different words if they are correct.
- **It scores how natural you sound.** You get a score from 1 to 5 and a short reason. The score is drawn as
  the five strokes of 正, which people in China use to count.
- **It gives tips for natural Chinese.** You can get a tip when your answer is correct. The tip tells you
  what people say in daily speech. [See an example](#tips-for-natural-chinese)
- **It gives hints.** The first hints show some of the words. The next hints show how each sentence starts.
- **It works during your reviews.** The add-on can write a text while you look at the question. Thus the
  text is frequently ready when you show the answer. If you stop, the add-on keeps your answer. You can
  try a text again at any time.
- **It works with your cards.** The add-on finds the Chinese word and its meaning automatically.
- **It shows the meaning of a word.** Point at a Chinese word to see its pinyin and meaning. This also
  works in the answer that you type.
- **It reads the Chinese aloud.** This is optional. You hear the same pinyin or jyutping that you see, and
  you can start from any word. Mandarin and Cantonese each have a voice. Each voice is a free download
  that operates on your computer.
- **It can use southern Mandarin.** This is optional. It uses the daily words of southern China, for
  example 番茄 and not 西红柿.
- **You can practise Mandarin, Cantonese or both.** If you choose Cantonese, you write your answers in
  Cantonese. You get hints, corrections and a model answer in Cantonese with jyutping. If you choose
  both, you can answer in the two languages, and you always see the two model answers.
- **It knows your decks.** If you have a card for a new word, the add-on shows you the deck. It does
  not add a second card.
- **It shows you when it is not sure.** Orange pinyin is a guess.
- **It uses your own Gemini key.** If one model has no more free requests, the add-on uses the next model.

## See it

![A card on the left. On the right, the learner's Chinese is marked "Not quite: 3 fixes", with moved, extra and missing words shown and explained.](docs/images/corrections.png)

### Tips for natural Chinese

You can see a **Tip** below your corrections. A tip is useful information, not a mistake. In this
example, 买一些水果 is correct. The tip tells you that people often say 买点水果.

![An answer marked "Nearly right: 1 fix", with 会 changed to 要. Below it is the tip: In everyday speech, people often say 买点水果 instead of 买一些水果 to sound more natural.](docs/images/tip.png)

*Only this picture has the orange outline.*

### How the add-on finds the correct reading

Many characters have more than one reading. For example, 落 is *là* when you leave an object behind.
But it is usually *luò*, which means "to fall". The add-on finds the reading for your sentence. The popup
shows all the readings:

![The popup for 落 in 我昨天把伞落在车上了: là, marked "Used here", and luò, marked "Most common", each with its own meaning](docs/images/readings.png)

1. **The full word.** In 落后 (to fall behind), 落 is always *luò*. The dictionaries give this reading.
2. **The words near it.** This sentence has the pattern 把 + an object + 落在 + a place. It says that you
   left your umbrella in the car. Thus the reading is *là*.
3. **Gemini, if the reading is still a guess.** No rule applies to 叶子落在地上 (the leaves fall to the
   ground). When Gemini writes a text, it also gives the reading that it means. The add-on accepts only a
   reading that is in the dictionary.

If the add-on is still not sure, the pinyin is orange. The popup then shows **Likeliest here** and not
**Used here**. **Most common** is the usual reading of a character in Chinese words. It does not change
with your sentence.

### More pictures

Click a heading to open it. If you are a new user, read the [quick guide](docs/QUICK_GUIDE.md) first.

<details>
<summary><b>The add-on writes a text while you look at the question</b></summary>

![The panel writes a text on the question side, says it is ready, and shows it with the answer](docs/images/ahead.gif)

</details>

<details>
<summary><b>Translate a text</b></summary>

![An English text with a box for your Chinese](docs/images/translate.png)

</details>

<details>
<summary><b>Select the difficulty</b></summary>

![The level list open, showing Words I know, A few new words, Next level and Beyond HSK](docs/images/level-menu.png)

</details>

<details>
<summary><b>How the add-on finds your HSK level</b></summary>

The add-on looks for HSK tags and deck names on your cards, such as `HSK3` or `HSK 3`. It counts a tag
or deck if you studied a fifth of its words, and a minimum of 20 words. Your level is the highest level
that it counts.

For example, you studied 200 of the 500 words with the tag `HSK3`. You also studied 25 of the 1,600 words
with the tag `HSK5`. Your level is HSK 3.

If your cards have no HSK tags or deck names, the add-on uses HSK 3. You can always select the level in
the settings. [More about HSK levels](docs/USER_GUIDE.md#settings)

</details>

<details>
<summary><b>See the corrections, and other ways to say the text</b></summary>

![The same corrections, with the model answer and another natural way to say it below](docs/images/model-answer.png)

</details>

<details>
<summary><b>Listen, and start from a word</b></summary>

![A sentence being read aloud, with its sound drawn as a wave on a bar below. The mouse points at the bar, and the character said there is lit up in bright yellow-green. Then the volume and the speed slide out](docs/images/listen.gif)

[How to get the voices](docs/USER_GUIDE.md#practise-a-card)

</details>

<details>
<summary><b>Cantonese</b></summary>

![The model answer in Mandarin with pinyin, and below it in Cantonese with jyutping, each with a play button](docs/images/cantonese.png)

The default is Mandarin only. [How to change it](docs/USER_GUIDE.md#settings)

</details>

<details>
<summary><b>Point at a word</b></summary>

![The mouse pointing at several words, each showing a popup with its pinyin and meaning](docs/images/hover.gif)

</details>

<details>
<summary><b>Settings</b></summary>

![The settings page, with the choice of Mandarin, Cantonese or both, your HSK level, sentences, pinyin, the two voices, automatic texts and the word to practise](docs/images/settings-general.png)

</details>

<details>
<summary><b>Gemini models and free limits</b></summary>

![The list of Gemini models, each with a tick box, today's use and arrows](docs/images/models.png)

</details>

## Are the corrections reliable?

Usually, but not always. AI can miss a mistake or give an explanation that is not clear. No native speaker
examined the corrections. The pinyin comes from
[dictionaries and grammar rules](#how-the-add-on-finds-the-correct-reading). But the pinyin can be wrong for
words that have more than one reading. If you find an error, please
[open an issue](https://github.com/haelai77/Anki-Gemini-Addon/issues) and include the full sentence.

## More

<details>
<summary><b>For developers</b></summary>

```
python build.py                         # rebuild the install file
python -m unittest discover -s tests    # run the tests (needs requests)
```

| Folder in `gemini_chinese_tutor/` | Job |
| --- | --- |
| [`panel/`](gemini_chinese_tutor/panel/README.md), [`web/`](gemini_chinese_tutor/web/README.md) | The panel, its page and the word popup |
| [`practice/`](gemini_chinese_tutor/practice/README.md) | Saved texts, your answer and its corrections |
| [`collection/`](gemini_chinese_tutor/collection/README.md) | Your cards: the word on each, the words you know, your level, adding new words |
| [`gemini/`](gemini_chinese_tutor/gemini/README.md) | Prompts, the choice of model, and free limits |
| [`mandarin/`](gemini_chinese_tutor/mandarin/README.md), [`cantonese/`](gemini_chinese_tutor/cantonese/README.md) | Pinyin, jyutping and meanings |
| [`speech/`](gemini_chinese_tutor/speech/README.md) | Reading Mandarin and Cantonese aloud |
| [`settings/`](gemini_chinese_tutor/settings/README.md) | Your settings |
| [`vendor/`](gemini_chinese_tutor/vendor/README.md) | Packages and dictionaries from other people |

`addon.py` starts the add-on. [How the add-on is built](docs/ARCHITECTURE.md) has diagrams of the parts. It
also shows what occurs when you practise. The scripts in [`tools/`](tools/README.md) update the
dictionaries. [`tests/`](tests/README.md) explains the tests.

</details>

<details>
<summary><b>Licences</b></summary>

The code of the add-on has the [Apache License 2.0](LICENSE). You can use and change the code. If you give
the code, or something that you made from it, to other people, you must keep the credit in
[NOTICE](NOTICE).

The add-on includes
[pypinyin](https://github.com/mozillazg/python-pinyin), pypinyin-dict and
[jieba](https://github.com/fxsjy/jieba) (MIT), and dictionary files derived from
[CC-CEDICT](https://www.mdbg.net/chinese/dictionary?page=cc-cedict) (CC BY-SA 4.0). For Cantonese, it
includes [ToJyutping](https://github.com/CanCLID/ToJyutping) (BSD) with word data from
[rime-cantonese](https://github.com/rime/rime-cantonese) (CC BY 4.0). It also includes a dictionary file
derived from [CC-Canto](https://cantonese.org/) (CC BY-SA 3.0) and CC-CEDICT. The notices are in
`gemini_chinese_tutor/vendor/licenses`.

The voices are not part of the add-on. The add-on downloads a voice only if you ask for it.

- **Mandarin:** [MeloTTS](https://huggingface.co/myshell-ai/MeloTTS-Chinese) (MIT), in the format made by
  [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx).
- **Cantonese:** one voice from
  [Bert-VITS2 Cantonese](https://huggingface.co/hon9kon9ize/bert-vits2-cantonese) by hon9kon9ize (MIT). That
  model learned from [Common Voice](https://commonvoice.mozilla.org/) recordings.
  [This script](tools/convert_cantonese_voice.py) made the voice smaller. It uses the code of
  [MeloTTS](https://github.com/myshell-ai/MeloTTS) (MIT).

The two voices operate on [ONNX Runtime](https://onnxruntime.ai/) (MIT).

</details>

Google and Anki did not make this project and do not endorse it.
