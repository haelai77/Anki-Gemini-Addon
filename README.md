# Chinese practice with Gemini, for Anki

Practise the word on your current Anki card by translating a short English text into Chinese.
Gemini writes the text and marks your answer. **Pinyin and meanings come from dictionaries, not
from AI.**

![Typing a Chinese answer, clicking Check, and reading the corrections](docs/images/practice.gif)

*Pictures use sample cards and sample replies. In the moving ones, waiting times are shortened.*

## What it does

- **Uses words you have studied.** Texts are built from the words you have reviewed in Anki. You
  can also ask for a few new words, the next HSK level, or natural Chinese beyond HSK.
- **Explains mistakes.** You see what to change and why, with changes highlighted and wrong
  characters crossed out. Different wording is fine if it is correct.
- **Gives tips for sounding natural.** Even when your answer is right, you may get a tip on what
  people say in everyday speech. [See an example](#tips-for-sounding-natural)
- **Works beside your reviews.** Texts can be written while you look at the question, so they are
  often ready when you show the answer.
- **Works with your own cards.** It finds the Chinese word and its meaning by itself.
- **Looks up any word.** Point at a Chinese word for its pinyin and meaning.
- **Shows Cantonese too, if you like.** Turn it on to see the model answer in Cantonese with jyutping.
- **Is open about doubt.** Orange pinyin means the reading is a guess.
- **Uses your own Gemini key.** If one model runs out of free requests, the next takes over.

## See it

![A card on the left. On the right, the learner's Chinese is marked "Not quite: 3 things to fix", with moved, extra and missing words shown and explained.](docs/images/corrections.png)

### Tips for sounding natural

Under your corrections there may be a **Tip**: something useful to know that isn't a mistake. Here
买一些水果 is correct, and the tip says people often say 买点水果 instead.

![An answer marked "Nearly right: 1 thing to fix", with 会 changed to 要. Below it, outlined, is the tip: In everyday speech, people often say 买点水果 instead of 买一些水果 to sound more natural.](docs/images/tip.png)

*The orange outline is only in this picture.*

### More pictures

Click a heading to open it. New here? Start with the [quick guide](docs/QUICK_GUIDE.md).

<details>
<summary><b>Texts written while you look at the question</b></summary>

![The panel writes a text on the question side, says it is ready, and shows it with the answer](docs/images/ahead.gif)

</details>

<details>
<summary><b>Translate a text</b></summary>

![An English text with a box for your Chinese](docs/images/translate.png)

</details>

<details>
<summary><b>Choose how hard it is</b></summary>

![The level list open, showing Words I know, A few new words, Next level and Beyond HSK](docs/images/level-menu.png)

</details>

<details>
<summary><b>How your HSK level is worked out</b></summary>

The add-on looks for HSK tags and deck names on your cards, such as `HSK3` or `HSK 3`. A tag or
deck counts once you have studied a fifth of its words, and at least 20. Your level is the highest
one that counts.

For example, if you have studied 200 of 500 words tagged `HSK3` and 25 of 1,600 tagged `HSK5`, you
are at HSK 3.

If your cards have no HSK tags or deck names, it assumes HSK 3. You can always choose the level
yourself in the settings. [More about HSK levels](docs/USER_GUIDE.md#settings)

</details>

<details>
<summary><b>See what to fix, and other ways to say it</b></summary>

![The same corrections, with the model answer and another natural way to say it below](docs/images/model-answer.png)

</details>

<details>
<summary><b>The model answer in Cantonese</b></summary>

![The model answer in Mandarin with pinyin, and below it in Cantonese with jyutping](docs/images/cantonese.png)

Off by default. [How to turn it on](docs/USER_GUIDE.md#settings)

</details>

<details>
<summary><b>Point at a word</b></summary>

![The mouse pointing at several words, each showing a popup with its pinyin and meaning](docs/images/hover.gif)

</details>

<details>
<summary><b>Settings</b></summary>

![The settings page, with your HSK level, sentences, pinyin, writing in advance and the word to practise](docs/images/settings-general.png)

</details>

<details>
<summary><b>Gemini models and free limits</b></summary>

![The list of Gemini models, each with a tick box, today's use and arrows](docs/images/models.png)

</details>

## Before you install

- **You need cards with a Chinese word on them.** How they are laid out doesn't matter. If the add-on
  picks the wrong word, click **Wrong word?** and choose another. Cards with only a whole sentence
  aren't used.
- **You need a Chinese keyboard** to type your answers. [How to add
  one](docs/USER_GUIDE.md#set-up)
- **Simplified Chinese only.** Pinyin and meanings for Traditional characters can be wrong.
- **Tested only on Windows 11 with Anki 26.11.** It may work on Mac, Linux and older versions, but
  nobody has checked.
- **You need a Gemini API key** and must follow
  [Google's terms](https://ai.google.dev/gemini-api/terms). Among other things, they require you to
  be 18 or over, say the API is not for consumer use, and restrict free use of apps in the UK, EEA
  and Switzerland. It isn't clear how they apply when you bring your own key.

## Install

1. Download [`gemini_chinese_tutor.ankiaddon`](https://github.com/haelai77/Anki-Gemini-Addon/raw/main/gemini_chinese_tutor.ankiaddon).
2. In Anki, choose **Tools → Add-ons → Install from file…** and pick the file.
3. Restart Anki, start reviewing a Chinese deck and show an answer. The panel opens on the right.
4. Follow the steps in the panel to add your Gemini key.

To update, do the same with the new file. Your key, settings and saved texts are kept.

- **[Quick guide](docs/QUICK_GUIDE.md)**: one page with everything you need to start.
- **[Full guide](docs/USER_GUIDE.md)**: every setting, and help with problems.
- **[Privacy](docs/PRIVACY.md)**: what is sent to Google.

## Can I trust the corrections?

Mostly, but not completely. AI can miss a mistake or give a clumsy explanation, and the
corrections have not been checked by a native speaker. Pinyin is looked up in two dictionaries and
settled by grammar rules. That is more reliable than asking AI, but words with several readings can
still be wrong. If you find one, please
[open an issue](https://github.com/haelai77/Anki-Gemini-Addon/issues) with the whole sentence.

## More

<details>
<summary><b>For developers</b></summary>

```
python build.py                      # rebuild the install file
python -m unittest discover tests    # run the tests (needs requests)
```

| File in `gemini_chinese_tutor/` | Job |
| --- | --- |
| `main.py`, `panel.py`, `web/` | Anki hooks, the panel and the word popup |
| `gemini.py`, `models.py` | Prompts, the choice of model, and free limits |
| `pinyin_tools.py`, `dictionary.py` | Pinyin and meanings |
| `fields.py` | Finding the Chinese and the meaning on a card |
| `known_words.py`, `hsk_level.py` | The words you have studied, and your level |
| `compare.py`, `passages.py` | What changed in a correction, and saved texts |

`tools/build_dictionary.py` refreshes the dictionary from a new CC-CEDICT download.

</details>

<details>
<summary><b>Licences</b></summary>

The add-on's code is under the [Apache License 2.0](LICENSE). It includes
[pypinyin](https://github.com/mozillazg/python-pinyin), pypinyin-dict and
[jieba](https://github.com/fxsjy/jieba) (MIT), and dictionary files derived from
[CC-CEDICT](https://www.mdbg.net/chinese/dictionary?page=cc-cedict) (CC BY-SA 4.0). For Cantonese it
includes [ToJyutping](https://github.com/CanCLID/ToJyutping) (BSD) with word data from
[rime-cantonese](https://github.com/rime/rime-cantonese) (CC BY 4.0), and a dictionary file derived
from [CC-Canto](https://cantonese.org/) (CC BY-SA 3.0) and CC-CEDICT. Their notices
are in `gemini_chinese_tutor/vendor/licenses`.

</details>

This project is not made or endorsed by Google or Anki.
