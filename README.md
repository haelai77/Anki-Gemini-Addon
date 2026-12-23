# Chinese practice with Gemini, for Anki

Practise the word on your current Anki card by translating a short English text into Chinese.
Gemini writes the text and marks your answer. **Pinyin and meanings come from dictionaries, not
from AI.**

![A card on the left. On the right, the panel shows an English text, the learner's Chinese and two corrections.](docs/images/corrections.png)

*Screenshots use sample cards and sample replies.*

## What it does

- **Uses words you have studied.** Texts are built from the words you have reviewed in Anki. You
  can also ask for a few new words, the next HSK level, or natural Chinese beyond HSK.
- **Explains mistakes.** You see what to change and why, with changes highlighted and wrong
  characters crossed out. Different wording is fine if it is correct.
- **Works beside your reviews.** Texts can be written while you look at the question, so they are
  often ready when you show the answer.
- **Looks up any word.** Point at a Chinese word for its pinyin and meaning.
- **Is open about doubt.** Orange pinyin means the reading is a guess.
- **Uses your own Gemini key.** If one model runs out of free requests, the next takes over.

## See it

Click a heading to open it. The [user guide](docs/USER_GUIDE.md) explains every screen.

<details>
<summary><b>Translate a text</b></summary>

![An English text with a box for your Chinese](docs/images/translate.png)

</details>

<details>
<summary><b>Choose how hard it is</b></summary>

![The level list open, showing Words I know, A few new words, Next level and Beyond HSK](docs/images/level-menu.png)

</details>

<details>
<summary><b>See what to fix, and other ways to say it</b></summary>

![A marked answer with highlighted and crossed-out characters, and the model answer below](docs/images/model-answer.png)

</details>

<details>
<summary><b>Point at a word</b></summary>

![A popup with the pinyin and meaning of 杯子](docs/images/hover.png)

</details>

<details>
<summary><b>Settings</b></summary>

![The settings page, with your HSK level, sentences, pinyin and writing in advance](docs/images/settings-general.png)

</details>

<details>
<summary><b>Gemini models and free limits</b></summary>

![The list of Gemini models, each with a tick box, today's use and arrows](docs/images/models.png)

</details>

## Before you install

- **Your cards need a field called `Hanzi`**, and ideally one called `Meaning`. To check, click
  **Edit** below a card while you review. [You can use other
  names](docs/USER_GUIDE.md#use-other-field-names).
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

**[Read the user guide](docs/USER_GUIDE.md)** for settings, shortcuts and help with problems.
**[Read the privacy page](docs/PRIVACY.md)** to see what is sent to Google.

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
| `known_words.py`, `hsk_level.py` | The words you have studied, and your level |
| `compare.py`, `passages.py` | What changed in a correction, and saved texts |

`tools/build_dictionary.py` refreshes the dictionary from a new CC-CEDICT download.

</details>

<details>
<summary><b>Licences</b></summary>

The add-on's code is under the [Apache License 2.0](LICENSE). It includes
[pypinyin](https://github.com/mozillazg/python-pinyin), pypinyin-dict and
[jieba](https://github.com/fxsjy/jieba) (MIT), and dictionary files derived from
[CC-CEDICT](https://www.mdbg.net/chinese/dictionary?page=cc-cedict) (CC BY-SA 4.0). Their notices
are in `gemini_chinese_tutor/vendor/licenses`.

</details>

This project is not made or endorsed by Google or Anki.
