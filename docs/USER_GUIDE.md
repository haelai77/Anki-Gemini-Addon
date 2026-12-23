# User guide

- [Set up your Gemini key](#set-up-your-gemini-key)
- [Practise a card](#practise-a-card)
- [Read the corrections](#read-the-corrections)
- [Change the settings](#change-the-settings)
- [Choose Gemini models](#choose-gemini-models)
- [Use other field names](#use-other-field-names)
- [Solve problems](#solve-problems)

## Set up your Gemini key

A key lets the add-on use Gemini on your Google account.

![The setup screen, with a button to open Google AI Studio and a box for the key](images/setup.png)

1. Review a Chinese card and show its answer. The panel opens on the right.
2. Click **Open Google AI Studio** and sign in to Google.
3. Choose **Create API key**, then copy the key.
4. Paste it into the panel and click **Save key**.

Treat the key like a password. It is stored unencrypted on your computer, so don't share your
Anki add-ons folder.

## Practise a card

1. Show the card's answer. If no text is ready, click **Practise**.
2. Translate the English text into Chinese.
3. Click **Check**.

![The panel with an English text and a box for your Chinese](images/translate.png)

A blue bar at the top of the panel means Gemini is working. You can keep reviewing, and the text
will be saved to its card.

![The loading bar above the message "Writing your text"](images/writing.png)

**Show answer** gives you the model answer without marking. **New text** writes a different text
for the same word, at the level you choose:

| Level | What you get |
| --- | --- |
| **Words I know** | Only words you have studied. If Gemini uses another, it is asked to try once more, and any new words left are underlined |
| **A few new words** | Words you have studied, plus one or two new ones |
| **Next level** | Words and grammar from the next HSK level |
| **Beyond HSK** | Natural Chinese with no limit |

If you have studied only a few words, choose **A few new words**. There isn't enough to build a
text from yet.

### Shortcuts

| Keys | Action |
| --- | --- |
| **Ctrl+Shift+G** | Show or hide the panel (also **Tools → Translation panel**) |
| **Ctrl+Enter** | Press the panel's blue button |
| **Esc** | Go back to the card |

## Read the corrections

![A marked answer with two corrections, and the model answer opened below](images/model-answer.png)

- **Highlighted characters** were changed or added. **Crossed-out characters** should go.
- **Numbered notes** explain each mistake.
- **Model answer** is one good translation. Yours can differ and still be correct.
- **Underlined words** are words you haven't studied. **Add** makes a card for one, in the deck
  *Chinese practice words*.
- **Orange pinyin** is a guess, because the character has several readings. Check it before you
  learn it.

Point at a Chinese word to see its pinyin and meaning. This also works on the answer side of your
cards.

![A popup showing the pinyin and meaning of 杯子](images/hover.png)

## Change the settings

Click the gear in the panel.

![The settings page](images/settings.png)

- **Your HSK level** is worked out from HSK tags and deck names, such as `HSK3`. A level counts
  once you have studied a fifth of its words, and at least 20. Without such names, the add-on
  assumes HSK 3, so choose your level yourself.
- **Sentences in each text** can be 1 to 6.
- **Write texts in advance** writes texts for the card you're on and the next one. It is on by
  default and sends one or two requests for each new card, even if you don't practise it. To save
  your best models for marking, it uses those with 100 or more free requests a day, if you have any
  ticked.

## Choose Gemini models

Free keys have a daily limit for each model. The add-on tries the ticked models from top to
bottom. If one is used up, slow or not working, the next takes over.

- **Tick** the models you want, and use the **arrows** to change their order.
- **For the best Chinese**, tick **Gemini 4 Hydrogen**. It is off by default in case another app
  shares your key.
- **For speed**, move **Gemini 3.1 Flash-Lite** to the top. Its Chinese is slightly clumsier.

The numbers shown are the limits of one free account in December 2026. Yours may differ, and
Google can change them. If your key has billing turned on, Google may charge you for requests.

## Use other field names

The add-on reads the Chinese from a field called `Hanzi` and the meaning from one called `Meaning`.
If your cards use other names:

1. In Anki, choose **Tools → Add-ons**, select **Chinese practice with Gemini** and click **Config**.
2. Change `hanzi_field` and `meaning_field` to your names. Capital letters matter.
3. Click **OK** and move to the next card.

Only one name can be used at a time. If you change `hanzi_field`, cards with a `Hanzi` field,
including those made with **Add**, no longer count as studied words. The Chinese field should hold
just the word, without pinyin in brackets.

The same page has a few other options, each with a short explanation.

## Solve problems

| What you see | What to do |
| --- | --- |
| **No panel** | It appears only while you review. Press **Ctrl+Shift+G** |
| **This card has no Chinese in its "Hanzi" field** | [Set your field names](#use-other-field-names), or hide the panel with **Ctrl+Shift+G** |
| **Google didn't accept this key** | Copy the whole key again, or create a new one |
| **Google refused: …** | The rest of the message is Google's reason. A new key won't usually help |
| **Free limit reached for now** | Wait a minute and try again |
| **Today's free Gemini requests are used up** | Wait for the reset time shown in settings, or tick another model |
| **Couldn't reach Google** | Check your internet connection. Google may also be blocked on your network |
| **Gemini didn't say what is wrong** | Compare your answer with the model answer, or click **Check again** after an edit |
| **Anki doesn't open after you double-click the add-on file** | Look for a hidden "Install Anki add-on" box. Installing from inside Anki avoids this |

To remove the add-on, choose **Tools → Add-ons**, select it and click **Delete**. Your
cards stay. Your key and saved texts go too, but may stay in your Recycle Bin until you empty it.
