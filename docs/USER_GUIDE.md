# User guide

**In a hurry? The [quick guide](QUICK_GUIDE.md) is one page.**

Click a heading with a triangle to open it. Screenshots use sample cards and sample replies.

- [Set up](#set-up)
- [Practise a card](#practise-a-card)
- [Read your corrections](#read-your-corrections)
- [Look up and add words](#look-up-and-add-words)
- [Settings](#settings)
- [Gemini models and free limits](#gemini-models-and-free-limits)
- [Use your own cards](#use-your-own-cards)
- [Solve problems](#solve-problems)

## Set up

<details>
<summary><b>Install or update the add-on</b></summary>

1. In Anki, choose **Tools → Add-ons → Get Add-ons…**
2. Paste `1820625748`, the code from [the add-on's page on AnkiWeb](https://ankiweb.net/shared/info/1820625748), and click **OK**.
3. Restart Anki.

Anki checks for new versions about once a day and offers to install them. To check now, click **Check
for Updates** in the **Add-ons** window. Your key, settings and saved texts are kept.

**From a file.** You can also download [`gemini_chinese_tutor.ankiaddon`](https://github.com/haelai77/Anki-Gemini-Addon/raw/main/gemini_chinese_tutor.ankiaddon)
and choose **Install from file…** instead. That copy gets no updates: to update it, do the same with the
new file. Don't install both, or Anki has two copies of the add-on.

</details>

<details>
<summary><b>Add your Gemini key</b></summary>

A key lets the add-on use Gemini on your Google account.

1. Review a Chinese card and show its answer. The panel opens on the right.
2. Choose what you're practising: **Mandarin**, **Cantonese** or **Both**. You can [change this later](#settings).
3. Click **Open Google AI Studio** and sign in to Google.
4. Choose **Create API key**, then copy the key.
5. Paste it into the panel and click **Save key**. The add-on checks it with Google first.

![The setup screen, with the choice of Mandarin, Cantonese or both, a button to open Google AI Studio and a box for the key](images/setup.png)

If the key is wrong, you see why and can paste it again:

![The setup screen with the message "Google didn't accept this key"](images/setup-bad-key.png)

Treat the key like a password. It is stored unencrypted on your computer, so don't share your Anki
add-ons folder. To replace it later, click the gear, then **Change** next to **Gemini key**.

</details>

<details>
<summary><b>Type in Chinese</b></summary>

You need a Chinese keyboard to type your answers: you type `nihao` and pick 你好. Add it once:

| | Add the keyboard |
| --- | --- |
| **Windows 11** | **Settings → Time & language → Language & region → Add a language**, then choose **Chinese (Simplified, China)** |
| **Mac** | **System Settings → Keyboard → Text Input → Edit**, click **+**, then choose **Chinese, Simplified** and **Pinyin - Simplified** |
| **Ubuntu** | Install `ibus-libpinyin`, log out and in again, then add **Chinese (Intelligent Pinyin)** under **Settings → Keyboard → Input Sources** |

Then, on Windows:

| To do this | Press |
| --- | --- |
| Switch between your keyboards | **Windows + Space**. **Left Alt + Shift** usually works too |
| Switch between Chinese and English on the Chinese keyboard | **Shift** |
| Pick the first suggestion, or another one | **Space**, or its number |
| Type ü, as in 绿 (lǜ) | **V**: type `lv` |

To switch keyboards on a Mac, press **Control + Space**. On Ubuntu, press **Super + Space**.

For Cantonese, a Mac has its own keyboard: choose **Cantonese, Traditional** and **Phonetic - Cantonese**. Windows has
no jyutping keyboard of its own, so you need to install one separately.

The steps for Mac and Ubuntu come from their guides and were not tried with this add-on.

</details>

<details>
<summary><b>Show or hide the panel</b></summary>

Press **Ctrl+Shift+G**, or choose **Tools → Translation panel**. The panel appears only while you
review. You can [choose other keys](#settings).

![Anki's Tools menu with Translation panel ticked at the bottom](images/tools-menu.png)

</details>

<details>
<summary><b>Move the panel, or use it with other add-ons</b></summary>

Drag the panel by its title to the other side of the card, or out into its own window. You can also choose
**Panel side** in the settings. To change its width, drag its edge. All of this is remembered when you restart Anki.

With **Auto**, the panel goes on the right, or on the left if another add-on's panel is on the right. If both
sides are taken, the two panels share one side as tabs. Click a tab at the bottom to switch.

</details>

## Practise a card

<details>
<summary><b>Translate a text</b></summary>

1. Show the card's answer. If no text is ready, click **Practise**:

   ![The panel with a level list and a blue Practise button](images/ready.png)

2. Translate the English text. The answer box says which language to type.
3. Click **Check**.

![A card on the left, and an English text with a box for your Chinese on the right](images/translate.png)

Here is the whole thing, with the waiting time shortened:

![Typing a Chinese answer, clicking Check, reading the corrections, pointing at words for their pinyin and meaning, and listening while each word lights up](images/practice.gif)

If you're stuck, click **Hint** to see some words you could use. **Another hint** shows how each
sentence starts. Point at a word for its meaning.
Hints use none of your Gemini requests, except to add Cantonese to an older text that has none.

![Two hints below the answer box: words you could use, and the first words of each sentence](images/hint.png)

**Show model answer** gives you the whole model answer without marking. **Hide model answer** hides it again. When
you come back to the card, it is hidden too, and so are the hints:

![The model answer and new words, shown below an empty answer box](images/show-answer.png)

Texts are saved, so when you come back to a card you see its last one. The last five are kept for
each card: use **Previous text** and **Next text** under the level list to go through them.

Your answer and its corrections are saved too. If you had only typed half of it, it is still there when
you come back the same day. Once it is marked, or on a later day, the box is empty so that you can try
the text again, and **Show my last answer** brings your answer and its corrections back.

To start again straight away, click **↻** at the top.

</details>

<details>
<summary><b>Choose how hard the texts are</b></summary>

Open the **Level** list. Your choice applies to texts written from now on. Texts already written,
often including the next card's, keep the old level. Click **New text** to replace one.

![The level list open, showing Words I know, A few new words, Next level and Beyond HSK](images/level-menu.png)

| Level | What you get |
| --- | --- |
| **Words I know** | Only words you have studied. If Gemini uses others, it is asked to try once more, and any left are underlined |
| **A few new words** | Words you have studied, plus one or two new ones |
| **Next level** | Words and grammar from the next HSK level |
| **Beyond HSK** | Natural Chinese with no limit |

The HSK level comes from your tags and decks. See **Your HSK level** under [Settings](#settings).

If you have studied only a few words, choose **A few new words**. There isn't enough to build a
text from yet.

</details>

<details>
<summary><b>What you see while Gemini is writing</b></summary>

A blue bar at the top of the panel means Gemini is working. Writing usually takes 5 to 15 seconds.
You can keep reviewing, and the text will be saved to its card.

![The loading bar above the message "Writing your text"](images/writing.png)

With **Write texts automatically** on, writing starts while you are still looking at the question:

![The question side of a card, with the loading bar and "Writing a text for this card"](images/question-side.png)

The text stays hidden until you show the answer, so it can't give the card away:

![The question side of a card, with the message "Your text is ready"](images/question-ready.png)

From question to answer, with the waiting time shortened:

![The panel writes a text on the question side, says it is ready, and shows it with the answer](images/ahead.gif)

</details>

<details>
<summary><b>Listen to the Chinese</b></summary>

Click the play button under the model answer, the Cantonese answer, your own answer or the other way
to say it.

Mandarin and Cantonese each have a voice of their own. The first time, the panel asks before it downloads one:
189 MB for Mandarin, and 119 MB for Cantonese, or 101 MB if you have the other. After that it works without internet.
The sound is made on your computer once you start on a text, so it is usually ready when you click.

![A sentence being read aloud, with its sound drawn as a wave on a bar below. The mouse points at the bar, and the character said there is lit up in bright yellow-green. Then the volume and the speed slide out](images/listen.gif)

- **Click a character in the text** to hear it from there. This works once the voice is downloaded.
- **The bar** draws the sound as a wave, with a blue line where you are. Point at it, and the character said
  there lights up. Point at a character, and a line on the bar shows where it is said. You can also click or
  drag on the bar. With the keyboard, **←** and **→** go word by word.
- **It says the pinyin or jyutping you see.** Pinyin is said with the tones people use in speech: 你好 is said *ní hǎo*. If the
  pinyin is orange, both can be wrong.
- **Speed:** point at the speed under the play button, and 1×, 0.75× and 0.5× slide out. Click one. It works while
  a sentence is playing, and is remembered.
- **Volume:** point at the speaker above the play button, and a bar from 0 to 100 slides out. Drag it, or press the arrow
  keys while you point at it. Click the speaker to mute, and click again to undo that. It is remembered, and
  doesn't change the sound of your cards.

</details>

<details>
<summary><b>Keyboard shortcuts</b></summary>

| Keys | Action |
| --- | --- |
| **Ctrl+Shift+G** | Show or hide the panel |
| **Ctrl+Enter** | Press the panel's blue button |
| **Esc** | Go back to the card |

</details>

## Read your corrections

<details>
<summary><b>What the colours and lines mean</b></summary>

![A marked answer. 在我家 is crossed out after 吃晚饭 and highlighted before it. An extra 的 is crossed out, and 中国 is highlighted](images/corrections.png)

| You see | It means |
| --- | --- |
| **Highlighted characters** | Added, or put in place of what you wrote |
| **Crossed-out characters** | You wrote these, and they should go. A word in the wrong place is crossed out there and highlighted where it belongs |
| **Notes below** | What you wrote (crossed out) → what is better, and why |
| **Tip** | Something useful that isn't a mistake, such as a more natural way to say it. [See an example](../README.md#tips-for-natural-chinese) |
| **Characters underlined in orange**, in the model answer | A word you haven't studied |
| **Orange pinyin** | A guess. See [Look up and add words](#look-up-and-add-words) |

This example shows all three kinds of change:

- **Moved:** 在我家 is crossed out after 吃晚饭 and highlighted before it.
- **Extra:** the second 的 is crossed out.
- **Missing:** 中国 is highlighted.

</details>

<details>
<summary><b>The three results</b></summary>

Gemini decides which one you get.

**Correct.** Your wording can differ from the model answer and still be correct. Your answer is shown with its
pinyin, and you can listen to it.

![A correct answer with its pinyin, followed by a tip, the model answer and another natural way to say it](images/correct.png)

**Nearly right.** Usually small mistakes.

![An answer marked "Nearly right: 1 fix"](images/nearly-right.png)

**Not quite.** Usually the meaning is wrong, something important is missing, or there are several
mistakes, as in the first example above.

To try again, edit your answer and click **Check again**.

</details>

<details>
<summary><b>How natural it sounds</b></summary>

Below your corrected answer, a score from 1 to 5 shows how natural your own wording sounds, with a short reason.
The score is drawn as the character 正. It has five strokes, so people in China count with it like tally marks.
You get one stroke for each point.

| Score | Name | What it means |
| --- | --- | --- |
| 1 | Confusing | It is hard to understand |
| 2 | Awkward | A native speaker has to read it twice |
| 3 | Translated | It is clear, but it follows the English |
| 4 | Natural | It is a little formal, or like a textbook |
| 5 | Native | A native speaker would say it like this to a friend |

- An answer can be correct and still get a 3 or a 4.
- An answer with a mistake gets 4 at most.
- Gemini gives the score, so see it as a guide. Answers that you checked before this was added have no score.

</details>

<details>
<summary><b>Answer in Cantonese</b></summary>

Choose **Cantonese** under **I'm practising** in the [settings](#settings). Then every answer is marked as Cantonese,
and the hints are in Cantonese too.

With **Both** or **Mandarin**, you can also just type in Cantonese. The add-on sees it from words such as 唔, 喺 and 嘅,
and marks that answer as Cantonese.

![An answer in Cantonese, corrected with jyutping, and the Cantonese model answer above the Mandarin one](images/cantonese-answer.png)

- The corrections and the model answer come with jyutping. The Mandarin model answer is still there, below it.
- Traditional and simplified characters are both fine, and so are the usual spellings, such as 黎 for 嚟.
  You get your corrections in the characters you typed.
- Mandarin words in a Cantonese sentence, such as 我們 for 我哋, are corrected.
- With **Both** or **Mandarin**, an answer that mixes the two, or could be either, such as 你好, is marked as Mandarin.
- You can listen to it, with the [Cantonese voice](#practise-a-card).

</details>

<details>
<summary><b>The model answer and other ways to say it</b></summary>

After a correction, click **Model answer and other ways to say it**. The model answer is one good
translation, not the only one. To see it in Cantonese too, choose
**Cantonese** or **Both** in the [settings](#settings).

![The model answer and another natural way to say it, opened below the corrections](images/model-answer.png)

The last line tells you which Gemini models wrote the text and marked your answer.

</details>

<details>
<summary><b>How far to trust it</b></summary>

- **Corrections** come from AI. It can miss a mistake or explain one badly.
- **Pinyin and meanings** come from dictionaries, not from AI. Where a character has several readings
  and the rules can't tell, Gemini helps to choose one of them. Pinyin can still be wrong for
  characters with several readings.
- **Cantonese answers** are written by AI, but the jyutping comes from dictionaries. It matched 98.5%
  of the syllables in a collection of recorded Hong Kong conversations, which was also used to
  improve it. Many words have more than one accepted reading.
- **Tone changes** in speech aren't shown. 一 is always yī and 不 is always bù, although 一个 is said
  *yí gè*. When you listen, you do hear them.
- **The voices** are made by a computer. They are told the right syllables and tones, but the rhythm isn't
  always natural. The Cantonese one is less precise: its tones 3 and 5 sound much alike, and no Cantonese
  speaker has checked it yet. For tones, go by the jyutping.

</details>

## Look up and add words

<details>
<summary><b>Point at a word for its pinyin and meaning</b></summary>

Point at a Chinese word in the panel. It also works on your own answer while you're still typing it,
so you can check a word before you press **Check**. It doesn't work on crossed-out characters.

![A popup showing the pinyin and meaning of 晚饭](images/hover.png)

It also works on your cards once the answer is shown.

![The same kind of popup on a card, for 请](images/hover-card.png)

The last line says whether you have studied the word.

</details>

<details>
<summary><b>Orange pinyin</b></summary>

Some characters have several readings. Orange pinyin means the add-on isn't sure it chose the right
one. Check it before you learn it. Under **New words**, each reading is listed with its own meaning,
the likeliest first.

![背 with orange pinyin. Under New words, bèi and bēi each have their own meaning](images/uncertain.png)

Here the right reading is bèi, "to learn by heart". The popup shows guesses in orange too, and gives
each reading with its own meaning:

![The popup for 背: bèi, marked "Likeliest here", and bēi, each in orange with its own meaning](images/hover-unsure.png)

- **Likeliest here** is the add-on's best guess for this sentence. If it's sure, it says **Used here**
  and the pinyin isn't orange.
- **Most common** is the reading that character usually has in Chinese words. It can differ from the one
  used here. If no reading clearly wins, as with 长, nothing is marked.

When Gemini writes a text, it also goes through a fixed list of about 65 characters like these, and
says which of the dictionary's readings each one has there. If it agrees with the add-on, the pinyin
is shown as normal. If not, you see Gemini's choice in orange.

This helps a lot, but it isn't perfect. In a small test with 40 hard examples, the add-on alone got 29
right, and with Gemini 3.1 or 3.5 Flash-Lite it got 38 and 36. A wrong reading can still appear
without orange. Texts written before this was added don't have Gemini's choices.

</details>

<details>
<summary><b>Add a new word to Anki</b></summary>

Words in the model answer that you haven't studied are listed under **New words**, once your answer
is marked or you click **Show model answer**.

**If you already have a card for the word,** you see its deck and tags instead of **Add**, so you
don't get it twice:

![落 là under New words, with the line "In your deck HSK 6 (5400 Words), not studied yet" and a Move to front button](images/word-mine.png)

**Move to front** makes it one of the next new cards in that deck. It changes nothing else, and
**Ctrl+Z** undoes it. If the card you are on is new and in the same deck, the word goes just after it.
If your deck shows new cards in random order, moving a card makes no difference.

Cards count by reading. If you only have 落 as *luò*, "to fall", you can still add it as *là*, "to
leave behind".

The add-on looks in all your decks, but it can't match a card that only has traditional characters. For
those it offers **Add** even if you have the word.

**If you don't have one,** click **Add** to make a card.

![邀请 under New words, with its button now reading Added](images/word-added.png)

The card goes in the deck *Chinese practice words*, or another one you choose in the settings under
**Deck for new words**. It has the word, its pinyin and meaning, and the text you found it in. It gets
no HSK tag, because the add-on has no HSK word list of its own.

A word counts as studied once you have reviewed a card for it in any deck. Then it isn't listed here,
even if the text uses another of its readings.

</details>

## Settings

Click the gear in the panel. Changes are saved at once. It works before you show the answer too,
except for choosing the word, which would give the card away.
To find a setting, type a word in the search box at the top.

![The settings page](images/settings-general.png)

<details>
<summary><b>I'm practising</b></summary>

Choose **Mandarin**, **Cantonese** or **Both**:

| | You answer in | Hints | Model answer |
| --- | --- | --- | --- |
| **Mandarin** | Mandarin | Mandarin | Mandarin |
| **Cantonese** | Cantonese | Cantonese | Cantonese first, with Mandarin below |
| **Both** | Either one | Mandarin | Both, always |

With **Cantonese** or **Both**, choose **Traditional** or **Simplified** under **Cantonese characters**.

![The model answer in Mandarin with pinyin, and below it in Cantonese with jyutping, each with a play button](images/cantonese.png)

- Cantonese comes with jyutping. Point at a word in an answer for its jyutping and meaning.
- The Cantonese version takes the place of the second Mandarin answer.
- Your choice doesn't change which words are used. Texts are still written from the words you have studied and your HSK
  level, and **New words** are still in Mandarin with pinyin.
- New texts come with their Cantonese version. A text you already had gets one when you open the model answer, or
  when you ask for a hint with **Cantonese** chosen. That uses one more request.
- If **Cantonese answer** was on in an earlier version, you now have **Both**.

</details>

<details>
<summary><b>Your HSK level</b></summary>

![The HSK list open, showing Auto and HSK 1 to 9](images/hsk-menu.png)

**How Auto works it out**

1. It looks at the tags and deck names of all your cards for a level, such as `HSK3`, `hsk_4` or
   `HSK 2 Vocabulary`. `HSK 3.0` on its own is ignored, because it is the name of the newer exam.
2. For each tag and deck, it counts the words you have studied. A card counts from the first time
   you review it.
3. A tag or deck counts once you have studied a fifth of its words, and at least 20. This stops a
   few difficult words from raising your level.
4. Your level is the highest one that counts.

| Tag | Words | Studied | Counts? |
| --- | --- | --- | --- |
| `HSK2` | 150 | 150 | Yes |
| `HSK3` | 500 | 200 | Yes, so your level is **HSK 3** |
| `HSK5` | 1,600 | 25 | No, that is less than a fifth |

It is an estimate of how far you have got in your decks, not a test. It doesn't look at how well
you remember the words, or at your answers. It updates as you study.

**If your cards have no HSK tags or deck names**, the add-on assumes HSK 3. Choose your level from
the list instead. Your choice stays until you change it or go back to **Auto**.

**What the level changes**

| Level for texts | Words | Grammar |
| --- | --- | --- |
| **Words I know** | The words you have studied, whatever their HSK level | Up to your HSK level |
| **A few new words** | The same, plus one or two new ones | Around your HSK level |
| **Next level** | One HSK level above yours | One HSK level above yours |
| **Beyond HSK** | No limit | No limit |

Gemini is also told your level when it marks an answer. The add-on checks new words against the
words you have studied, not against an official HSK list, so Gemini decides what fits a level.

</details>

<details>
<summary><b>Sentences in each text</b></summary>

![The sentences list open, showing 1 to 6](images/sentences-menu.png)

Choose 1 to 6. If **Write texts automatically** is on, the card you're on gets a text of the new length
at once, and other cards get one when you come to them. That takes a request for each card. A text that
you are still answering stays. The old texts are kept under **Previous text**.

If it is off, texts already written keep their length. Click **New text** to replace one.

</details>

<details>
<summary><b>Pinyin</b></summary>

Choose what happens to the pinyin above Chinese sentences:

- **Show:** it is always there.
- **Blur:** it is blurred until you point at a word, in the sentence or on the bar for listening.
- **Hide:** it is gone, but you can still point at a word for its pinyin and meaning.

This sets it for every sentence, and for the jyutping too if you're practising Cantonese or both. The switches in the panel set
it for one kind of sentence each: your corrected answer, the model answer, and the Cantonese. So you can
blur one and keep the others. If they differ, the settings say **Different ones**.

</details>

<details>
<summary><b>Southern Mandarin</b></summary>

Tick it to have Gemini prefer the everyday wording of southern China, above all Guangdong, over northern
wording. It is still standard Mandarin, not Cantonese, and it is off by default. These are only examples:

| Off | On |
| --- | --- |
| 西红柿 | 番茄 |
| 自行车 | 单车 |
| 出租车 | 的士 |
| 洗澡 | 冲凉 |
| 哪儿, 一点儿 | 哪里, 一点 |

- It changes the model answers of new texts, and what the feedback suggests as more natural. Click
  **New text** to replace a text you already have.
- The add-on itself takes off the northern 儿, also in texts you already have: 一会儿, 一点儿 and 玩儿 become
  一会, 一点 and 玩, and 哪儿, 这儿 and 那儿 become 哪里, 这里 and 那里. If you have a card for 一会儿, it
  counts for 一会 too.
- Both kinds of word count as correct in your answers, whether it is on or off.
- If the word on your card is a northern one, such as 西红柿, the text still uses it.
- With **Words I know**, a southern word can appear if you have studied the northern one. It is marked
  as new until you have studied it too.

</details>

<details>
<summary><b>Read Mandarin aloud and Read Cantonese aloud</b></summary>

These add the play buttons for each language. Untick one to hide its buttons.

- **MeloTTS on Hugging Face** and **Bert-VITS2 Cantonese on Hugging Face** open the pages of the voices.
- **Delete this voice** frees 100 to 190 MB. With the last voice, the audio kept below is deleted too. Do this
  before you delete the add-on, because Anki doesn't remove them with it.
- The sound is made as you practise, even if you don't listen.
- A voice uses some 300 to 400 MB of memory while you practise, and gives it back after five quiet minutes.

</details>

<details>
<summary><b>Keep audio</b></summary>

Keeps the sentences that were made, so that they start at once the next time, also after you restart Anki.
You see it once you have a voice.

- A text with its correction takes up about 1 MB. At 100 MB, the audio you haven't heard for longest is
  deleted first.
- If you untick it, it asks before it deletes what was kept. Sentences can always be made again.

</details>

<details>
<summary><b>Write texts automatically</b></summary>

Writes texts for the card you're on and the next one, so they are often ready when you show the
answer. It is on by default. To turn it off, untick it in the panel,
before or after you show the answer. The same switch is in the settings.

**It pauses while you go through cards quickly.** After three cards in a row of less than 10 seconds
each, it stops writing, so your free requests aren't spent on texts you won't use. It starts again
when you stay on a card for about 10 seconds, or click **Practise**.

It usually sends one or two requests for each card that has no saved text yet, or only texts with
another number of sentences than you chose, even if you don't
practise it. To save your best models for marking, it uses those with 100 or more free requests a
day, if you have any ticked. If you run out of free requests, turn it off. Hiding the panel with
**Ctrl+Shift+G** stops it too.

</details>

<details>
<summary><b>Deck for new words</b></summary>

Where **Add** puts words you have no card for. It starts as *Chinese practice words*, which is made
when you add the first one.

</details>

<details>
<summary><b>Panel side and shortcut</b></summary>

**Panel side** is **Auto**, **Right**, **Left** or **Own window**. See
[how the panel shares space with other add-ons](#set-up).

**Shortcut** shows the keys that show and hide the panel. Click **Change** and press others, or clear the box
for none. If something else in Anki uses the same keys, neither may work, so the settings tell you.

</details>

<details>
<summary><b>Word to practise</b></summary>

The word used on the card you're on, and whether you or the add-on chose it. **Change** does the same
as **Wrong word?**. See [Use your own cards](#use-your-own-cards).

</details>

<details>
<summary><b>Gemini key</b></summary>

Click **Change**, paste the new key and click **Save key**. **Back** keeps the old one.

</details>

<details>
<summary><b>Gemini models</b></summary>

The list of models is lower down on the same page. See
[Gemini models and free limits](#gemini-models-and-free-limits).

</details>

<details>
<summary><b>Version and updates</b></summary>

The last line of the settings shows which version you have. **Check for updates** looks for a newer one:

- If you installed the add-on from AnkiWeb, Anki looks there and offers to install it.
- If you installed it from a file, it looks on GitHub. **Download** gets the new file, which you then open to
  install it.

</details>

<details>
<summary><b>More options in Anki's Config window</b></summary>

Choose **Tools → Add-ons**, select **Chinese practice with Gemini** and click **Config**.

![The Config window, with the options on the left and explanations on the right](images/config.png)

Most of these can be changed in the panel. These can't:

| Option | What it does |
| --- | --- |
| `hover_on_cards` | `false` turns off the popup on your cards |
| `known_words_search` | An Anki search that limits which cards count as studied. For example, `-deck:Japanese` leaves out a deck called Japanese |
| `new_words_deck` | The deck that **Add** puts words in |

- **Restore Defaults**, then **OK**, clears your key and all your settings. **Cancel** keeps them.
- Your key is shown in this window, so hide it before you share a screenshot.

</details>

## Gemini models and free limits

<details>
<summary><b>Choose which models to use</b></summary>

The models are at the bottom of the settings page. The add-on tries the ticked ones from top to
bottom. If one is used up, slow or not working, the next takes over.

![The list of models, each with a tick box, today's use and arrows](images/models.png)

*This example uses a changed order, and Gemini 3 Flash has run out for the day.*

- **Tick** the models you want, and use the **arrows** to change their order.
- **For the best Chinese**, tick **Gemini 4 Hydrogen**. It is off by default in case another app
  shares your key.
- **For speed**, move **Gemini 3.1 Flash-Lite** to the top. Its Chinese is slightly clumsier.
- **Add another model** shows Google's other models for writing. Choose one and click **Add**. The add-on tries it
  once, and puts it at the end of your list if it works with your key. They are not tested with this add-on, so their
  Chinese can be worse. **×** removes it again.
- **Use the recommended models** undoes your changes. It appears once you have made some.

</details>

<details>
<summary><b>Free limits</b></summary>

Free keys have a daily limit for each model. The list shows how many requests the add-on has sent
today and when the limits reset. Requests from other apps aren't counted, but they use up the same
limits. **Not included in Google's free plan** means Google gives your key no free requests for that
model, so untick it.

The limits shown are those of one free account in December 2026. Yours may differ, and Google can
change them. **See your exact limits in Google AI Studio** opens Google's own page.

If your key has billing turned on, Google may charge you for requests.

</details>

## Use your own cards

You don't need to rename or change anything. The add-on finds the Chinese word and its meaning by
itself, and shows the word at the top, as in **Practising 请**.

<details>
<summary><b>If it picks the wrong word</b></summary>

1. Click **Wrong word?** next to the word.
2. Choose the field with the Chinese, or **The entire card**. Then click **Use this**. **Back** changes nothing.

![The question "What do you want to practise?" with the Chinese on the card, 花 and a sentence, and below them "The entire card"](images/choose-word.png)

The small text, such as *from "Front"*, is Anki's name for that part of the card. Your choice also
applies to your other cards made the same way, in every deck. If one of them has nothing in that
part, the add-on looks at the others.

- **A field:** Gemini gets the Chinese word in it and the meaning that the add-on finds on the card.
- **The entire card:** Gemini gets the text of every field too, and works out from it which meaning you
  are learning. For example, 花 can mean "flower" or "to spend". Pictures and sounds are not sent. This starts
  with your next text.
- **Let the add-on choose** undoes your choice.

</details>

<details>
<summary><b>Stop practising some cards</b></summary>

Click **Wrong word?**, then **Stop practising … cards**. This turns off every card made the same way,
in every deck. If your Chinese cards and other subjects are all Anki's "Basic" cards, that includes
the Chinese ones.

To undo it, show the answer of one of those cards and click **Turn on again**.

</details>

<details>
<summary><b>How it finds the word</b></summary>

Each card is made of parts, which Anki calls fields, such as Front and Back. Cards with the same parts
are of the same note type. For each note type, the add-on looks at up to 300 of your notes.

- **The word** comes from the part that usually holds a word from the dictionary. It can share that
  part with pinyin, English or a sentence.
- **The meaning** is short text in another language that isn't pinyin.
- **The names** of the parts, such as `Simplified` or `Example`, only help when two look alike.

| On your card | Word |
| --- | --- |
| Front: 学习, Back: to study | 学习 |
| Front: to study, Back: 学习 | 学习 |
| Front: 学习 (xué xí) | 学习 |
| Simplified: 学习, Traditional: 學習 | 学习 |
| Sentence: 我在学校学习。, Word: 学习 | 学习 |
| Front: What does 学习 mean?, Back: to study | 学习 |
| Front: to study, Back: 我在学校学习。 学习 | 学习 |

</details>

<details>
<summary><b>Cards it doesn't use</b></summary>

- **Whole sentences only.** There is no single word to practise, so it asks you which part to use.
- **Other subjects.** Cards without Chinese are left alone.
- **Japanese and Korean.** They are skipped, although they share many characters. If you learn Chinese
  through Japanese or Korean and your cards have no pinyin, click **This card is Chinese**.

With both Simplified and Traditional, Simplified is used. Pinyin and meanings for Traditional
characters can be wrong.

</details>

## Solve problems

<details>
<summary><b>The panel doesn't appear, or says my card has no Chinese</b></summary>

| What you see | What to do |
| --- | --- |
| **No panel** | It appears only while you review. Press **Ctrl+Shift+G** |
| **Nothing to practise on this card** | It has no Chinese, or looks Japanese or Korean. Keep reviewing |
| **Couldn't tell which word to practise** | Click **Choose the word** |
| **The add-on has been updated** | Close Anki and open it again |
| **Practice is off for … cards** | You turned it off. Click **Turn on again** to undo it |

</details>

<details>
<summary><b>I get an error from Google or Gemini</b></summary>

Your answer stays in the box, so you can try again.

**Rate limited** means too many requests in one minute. The button counts down to when there is room again:

![The message "Couldn't check your answer. Rate limited by Google." with the button "Retry in 42 s"](images/limit-error.png)

- Click **Retry in … s** and your request is sent by itself when the time is up. You can keep
  reviewing: the result is saved to the card it belongs to. **Cancel** stops it.
- If you don't click, nothing is sent. The button becomes **Try again** when the time is up.

This happens only when all the models you ticked are busy. Everything that uses the same Google
project shares the limits, so another app with your key can use them up too.

| What you see | What to do |
| --- | --- |
| **Google didn't accept this key** | Copy the whole key again, or create a new one |
| **That doesn't look like a key** | You may have copied something else. Copy the key again |
| **Google refused: …** | The rest of the message is Google's reason. A new key won't usually help |
| **Rate limited by Google** | Click **Retry in … s**, or wait and try again |
| **Today's free Gemini requests are used up** | Wait for the reset time in the message, or tick another model in the settings |
| **Couldn't reach Google** | Check your internet connection. Google may also be blocked on your network |
| **Gemini is overloaded**, or **took too long** | Try again. If it keeps happening, move another model to the top |
| **Gemini sent an incomplete answer**, **an unexpected answer** or **an empty text** | Try again |
| **Google couldn't check the key right now** | Try again in a few minutes |
| **Gemini does not know the model …** | Google may have removed it. Untick it |
| **Something unexpected went wrong** | Try again. If it happens again, [open an issue](https://github.com/haelai77/Anki-Gemini-Addon/issues) |
| **Gemini didn't say what is wrong** | Compare your answer with the model answer, or edit it and click **Check again** |

</details>

<details>
<summary><b>Reading aloud doesn't work</b></summary>

| What you see | What to do |
| --- | --- |
| **The download stopped** or **was damaged** | Click **Try again**. It goes on from where it was |
| **The voice doesn't work**, or **on this computer** | Click **Delete this voice** in the settings, then download it again |
| **Your computer's sound isn't responding** | Click play again. If other programs are silent too, restart your computer |
| No play buttons | Tick **Read Mandarin aloud** or **Read Cantonese aloud** in the settings. If it says it is not available, there is no voice for your kind of computer |

</details>

<details>
<summary><b>The pinyin or a correction is wrong</b></summary>

Please [open an issue](https://github.com/haelai77/Anki-Gemini-Addon/issues) with the whole
sentence. For a correction, include the English text and your answer too.

</details>

<details>
<summary><b>Anki doesn't open after I double-click the add-on file</b></summary>

Look for a hidden "Install Anki add-on" box. Installing from inside Anki avoids this.

</details>

<details>
<summary><b>Remove the add-on</b></summary>

Choose **Tools → Add-ons**, select **Chinese practice with Gemini** and click **Delete**. Your
cards stay. Your key and saved texts go too, but may stay in your Recycle Bin until you empty it.

</details>

What is sent to Google is on the [privacy page](PRIVACY.md).
