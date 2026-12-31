# Chinese practice with Gemini, for Anki

**More help:** [Quick guide](docs/QUICK_GUIDE.md) (one page) · [Full guide](docs/USER_GUIDE.md) (every setting,
and fixes for problems) · [Privacy](docs/PRIVACY.md) (what is sent to Google)

Practise the word on your current Anki card by translating a short English text into Chinese.
Gemini writes the text and marks your answer. **Pinyin and meanings come from dictionaries, not
from AI.**

## Install

You need cards with a Chinese word on them, a Chinese keyboard and your own free Gemini key.
[Check the limits and Google's terms first](#before-you-install).

**Get it from its [AnkiWeb page](https://ankiweb.net/shared/info/1820625748) to receive updates automatically.**

1. In Anki, choose **Tools → Add-ons → Get Add-ons…**
2. Paste this code and click **OK**: `1820625748`
3. **Restart Anki**, start reviewing a Chinese deck and show an answer. The panel opens on the right.
4. Follow the steps in the panel to add your Gemini key.

Anki checks for new versions about once a day and offers to install them. Your key, settings and saved
texts are kept.

<details>
<summary><b>Install from a file instead</b></summary>

Download [`gemini_chinese_tutor.ankiaddon`](https://github.com/haelai77/Anki-Gemini-Addon/raw/main/gemini_chinese_tutor.ankiaddon),
then choose **Tools → Add-ons → Install from file…** and pick it. A copy installed this way gets no
updates: to update it, do the same with the new file. Your key, settings and saved texts are kept.

Use one way or the other. With both, Anki has two copies of the add-on.

</details>

## Quick start

1. **Show a card's answer.** If there is no text yet, click **Practise**.
2. **Translate the English into Chinese** and click **Check**.
3. **Read what to fix**, then click **New text** for another one.

If it picked the wrong word, click **Wrong word?** and choose another. If you see no panel, press
**Ctrl+Shift+G** while you review.

<img src="docs/images/practice.gif" width="340" alt="Typing a Chinese answer, clicking Check, reading the corrections, pointing at words for their pinyin and meaning, and listening while each word lights up"> <img src="docs/images/options.gif" width="340" alt="Switching automatic texts off and on, turning on southern Mandarin and a Cantonese answer in the settings, then reading the Cantonese with jyutping">

*Pictures use sample cards and sample replies. In the moving ones, waiting times are shortened.*

## What it does

- **Uses words you have studied.** Texts are built from the words you have reviewed in Anki. You
  can also ask for a few new words, the next HSK level, or natural Chinese beyond HSK.
- **Explains mistakes.** You see what to change and why, with changes highlighted and wrong
  characters crossed out. Different wording is fine if it is correct.
- **Gives tips for sounding natural.** Even when your answer is right, you may get a tip on what
  people say in everyday speech. [See an example](#tips-for-sounding-natural)
- **Helps when you're stuck.** Hints give you some words first, then how each sentence starts.
- **Works beside your reviews.** Texts can be written while you look at the question, so they are
  often ready when you show the answer. Leave halfway, and your answer is still there when you come back.
  Try a text again whenever you like.
- **Works with your own cards.** It finds the Chinese word and its meaning by itself.
- **Looks up any word.** Point at a Chinese word for its pinyin and meaning, even in the answer you're typing.
- **Reads aloud, if you like.** Hear the sentences with the pinyin or jyutping you see, and jump
  to any word. Mandarin and Cantonese each have a voice: a free download that runs on your computer.
- **Speaks southern Mandarin, if you prefer.** Turn it on for the everyday wording of southern
  China, for example 番茄 rather than 西红柿.
- **Shows Cantonese too, if you like.** Turn it on to see the model answer in Cantonese with jyutping. Or
  just answer in Cantonese, and it is marked as Cantonese.
- **Knows your decks.** Meet a new word you already have a card for, and it shows you the deck
  instead of adding a second card.
- **Is open about doubt.** Orange pinyin means the reading is a guess.
- **Uses your own Gemini key.** If one model runs out of free requests, the next takes over.

## See it

![A card on the left. On the right, the learner's Chinese is marked "Not quite: 3 fixes", with moved, extra and missing words shown and explained.](docs/images/corrections.png)

### Tips for sounding natural

Under your corrections there may be a **Tip**: something useful to know that isn't a mistake. Here
买一些水果 is correct, and the tip says people often say 买点水果 instead.

![An answer marked "Nearly right: 1 fix", with 会 changed to 要. Below it is the tip: In everyday speech, people often say 买点水果 instead of 买一些水果 to sound more natural.](docs/images/tip.png)

*The orange outline is only in this picture.*

### How it knows which reading is right

Many characters have more than one reading. 落 is *là* when you leave something behind, but usually
*luò*, to fall. The add-on works out which one your sentence means, and the popup shows them all:

![The popup for 落 in 我昨天把伞落在车上了: là, marked "Used here", and luò, marked "Most common", each with its own meaning](docs/images/readings.png)

1. **The whole word.** In 落后 (to fall behind) it is always *luò*, so the dictionaries settle it.
2. **The words around it.** Here the pattern is 把 + something you carry + 落在 + a place, so you left
   your umbrella in the car: *là*.
3. **Gemini, if it is still a guess.** 叶子落在地上 (the leaves fall to the ground) fits no rule. When
   Gemini writes a text, it says which reading it means, but it can only choose from the ones in the
   dictionary.

If it still isn't certain, the pinyin is orange and the popup says **Likeliest here** instead of **Used
here**. **Most common** is the reading a character usually has in Chinese words, whatever your sentence
says.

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
<summary><b>Listen, and jump to a word</b></summary>

![A sentence being read aloud, with its sound drawn as a wave on a bar below. The mouse points at the bar, and the character said there is lit up in bright yellow-green](docs/images/listen.gif)

[How to turn it on](docs/USER_GUIDE.md#practise-a-card)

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

![The settings page, with your HSK level, sentences, pinyin, writing texts automatically and the word to practise](docs/images/settings-general.png)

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

## Can I trust the corrections?

Mostly, but not completely. AI can miss a mistake or give a clumsy explanation, and the
corrections have not been checked by a native speaker. Pinyin comes from
[dictionaries and grammar rules](#how-it-knows-which-reading-is-right), but words with several readings
can still be wrong. If you find one, please
[open an issue](https://github.com/haelai77/Anki-Gemini-Addon/issues) with the whole sentence.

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
| [`vendor/`](gemini_chinese_tutor/vendor/README.md) | Other people's packages and dictionaries |

`addon.py` starts it all. [How the add-on is built](docs/ARCHITECTURE.md) has diagrams of the parts and of
what happens when you practise. The scripts in [`tools/`](tools/README.md) refresh the dictionaries, and
[`tests/`](tests/README.md) explains the tests.

</details>

<details>
<summary><b>Licences</b></summary>

The add-on's code is under the [Apache License 2.0](LICENSE). You may use and change it, but if you
pass on the code or something made from it, you must keep the credit in [NOTICE](NOTICE). It includes
[pypinyin](https://github.com/mozillazg/python-pinyin), pypinyin-dict and
[jieba](https://github.com/fxsjy/jieba) (MIT), and dictionary files derived from
[CC-CEDICT](https://www.mdbg.net/chinese/dictionary?page=cc-cedict) (CC BY-SA 4.0). For Cantonese it
includes [ToJyutping](https://github.com/CanCLID/ToJyutping) (BSD) with word data from
[rime-cantonese](https://github.com/rime/rime-cantonese) (CC BY 4.0), and a dictionary file derived
from [CC-Canto](https://cantonese.org/) (CC BY-SA 3.0) and CC-CEDICT. Their notices
are in `gemini_chinese_tutor/vendor/licenses`.

The voices are not part of the add-on. They are downloaded if you ask for them. The Mandarin one is
[MeloTTS](https://huggingface.co/myshell-ai/MeloTTS-Chinese) (MIT), in the form made by
[sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx). The Cantonese one is a voice from
[Bert-VITS2 Cantonese](https://huggingface.co/hon9kon9ize/bert-vits2-cantonese) by hon9kon9ize (MIT), which
learned from [Common Voice](https://commonvoice.mozilla.org/) recordings. It was made smaller with
[this script](tools/convert_cantonese_voice.py) and the code of [MeloTTS](https://github.com/myshell-ai/MeloTTS)
(MIT). Both run on [ONNX Runtime](https://onnxruntime.ai/) (MIT).

</details>

This project is not made or endorsed by Google or Anki.
