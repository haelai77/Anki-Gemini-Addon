# How the add-on is built

The add-on shows a panel beside your Anki card. Gemini writes a short English text using the card's word,
you translate it into Chinese, and Gemini marks it. Pinyin, jyutping and meanings come from dictionaries, not
from Gemini.

The code is in `gemini_chinese_tutor/`. Each file holds one class and has the same name as the class. The one
exception is `gemini/prompts.py`, which holds only the texts sent to Gemini.

| Part | Job |
| --- | --- |
| `addon.py` | Starts everything and listens to Anki |
| [`panel/`](../gemini_chinese_tutor/panel/README.md) | The panel: follows the reviewer, carries out clicks, decides what to draw |
| [`practice/`](../gemini_chinese_tutor/practice/README.md) | The exercise: the text, your answer and its corrections |
| [`collection/`](../gemini_chinese_tutor/collection/README.md) | What is read from and added to your Anki collection |
| [`gemini/`](../gemini_chinese_tutor/gemini/README.md) | Requests to Google, prompts, models and limits |
| [`mandarin/`](../gemini_chinese_tutor/mandarin/README.md) | Pinyin and meanings |
| [`cantonese/`](../gemini_chinese_tutor/cantonese/README.md) | Jyutping and meanings |
| [`speech/`](../gemini_chinese_tutor/speech/README.md) | Reading Mandarin and Cantonese aloud |
| [`settings/`](../gemini_chinese_tutor/settings/README.md) | Your settings |
| [`web/`](../gemini_chinese_tutor/web/README.md) | The panel's page and the word popup |
| [`vendor/`](../gemini_chinese_tutor/vendor/README.md) | Other people's packages and dictionaries |

[`tests/`](../tests/README.md) and [`tools/`](../tools/README.md) are not part of the installed add-on.

## Folders and classes

An arrow means "uses". `Mandarin` and `Cantonese` stand for all the tools in their folders. Small helper
classes are left out; each folder's README lists them all.

```mermaid
flowchart LR
    Anki["Anki"]
    Google["Google Gemini"]
    Addon["addon.py: Addon"]
    Web["web: panel.js, hover.js"]

    subgraph panel["panel"]
        TutorPanel["TutorPanel"]
        PanelCommands["PanelCommands"]
        PanelState["PanelState"]
        PassageWriter["PassageWriter"]
        AnswerChecker["AnswerChecker"]
        Retries["Retries"]
        ReadAloud["ReadAloud"]
        CantoneseVersion["CantoneseVersion"]
        NewWordList["NewWordList"]
        BackgroundTasks["BackgroundTasks"]
        PanelDock["PanelDock"]
        PanelShortcut["PanelShortcut"]
        UpdateCheck["UpdateCheck"]
    end

    subgraph practice["practice"]
        PracticeSession["PracticeSession"]
        PassageStore["PassageStore"]
        Feedback["Feedback"]
        AnswerComparer["AnswerComparer"]
        Hints["Hints"]
    end

    subgraph speech["speech"]
        SpokenMandarin["SpokenMandarin"]
        SpokenCantonese["SpokenCantonese"]
        InstalledVoice["InstalledVoice"]
        SpeechEngine["SpeechEngine"]
        VoiceFiles["VoiceFiles"]
    end

    subgraph collection["collection"]
        Learner["Learner"]
        Vocabulary["Vocabulary"]
        NoteTypeFields["NoteTypeFields"]
        FieldDetector["FieldDetector"]
        OwnedCardFinder["OwnedCardFinder"]
        NewWordCards["NewWordCards"]
    end

    subgraph gemini["gemini"]
        Tutor["Tutor"]
        Prompts["prompts.py"]
        GeminiClient["GeminiClient"]
        ModelUsage["ModelUsage"]
        GeminiModel["GeminiModel"]
    end

    subgraph languages["mandarin and cantonese"]
        Cantonese["Cantonese"]
        Mandarin["Mandarin"]
    end

    Settings["settings: Settings"]
    AddonVersion["settings: AddonVersion"]
    Vendor["vendor: dictionaries, jieba, pypinyin, ToJyutping"]
    Downloads["Hugging Face, GitHub and PyPI"]

    Anki --> Addon
    Addon --> TutorPanel
    Addon --> PanelShortcut
    Addon --> Settings
    Addon --> Mandarin
    Addon --> Cantonese
    Web -->|"clicks"| PanelCommands
    PanelState -->|"what to draw"| Web

    TutorPanel --> PanelCommands
    TutorPanel --> PanelState
    TutorPanel --> PassageWriter
    TutorPanel --> AnswerChecker
    TutorPanel --> Retries
    TutorPanel --> ReadAloud
    TutorPanel --> CantoneseVersion
    TutorPanel --> NewWordList
    TutorPanel --> BackgroundTasks
    TutorPanel --> PanelDock
    TutorPanel --> UpdateCheck
    UpdateCheck --> AddonVersion
    TutorPanel --> PracticeSession
    TutorPanel --> PassageStore
    TutorPanel --> Learner
    TutorPanel --> NoteTypeFields
    TutorPanel --> Tutor

    AnswerChecker --> Feedback
    AnswerChecker --> AnswerComparer
    AnswerChecker --> Cantonese
    ReadAloud --> InstalledVoice
    InstalledVoice --> SpokenMandarin
    InstalledVoice --> SpokenCantonese
    InstalledVoice --> SpeechEngine
    InstalledVoice --> VoiceFiles
    SpokenMandarin --> Mandarin
    SpokenCantonese --> Cantonese
    VoiceFiles -->|"once, if you ask"| Downloads
    PanelState --> AnswerComparer
    CantoneseVersion --> Cantonese
    NewWordList --> OwnedCardFinder
    NewWordList --> NewWordCards
    NewWordList --> Mandarin
    BackgroundTasks --> GeminiClient

    PracticeSession --> Feedback
    PracticeSession --> Hints
    Feedback --> AnswerComparer
    Feedback --> Mandarin
    Feedback --> Cantonese
    Feedback --> GeminiModel

    Learner --> Vocabulary
    NoteTypeFields --> FieldDetector
    Vocabulary --> Mandarin
    FieldDetector --> Mandarin

    Tutor --> Prompts
    Tutor --> GeminiClient
    GeminiClient --> ModelUsage
    GeminiClient --> GeminiModel
    GeminiClient --> Google

    Cantonese --> Mandarin
    Cantonese --> Vendor
    Mandarin --> Vendor
```

`panel` and `collection` use `settings` too, which would only add clutter here. Between folders the arrows go
one way: `mandarin` and `gemini` know nothing of the others, and only `panel` knows them all. Within `panel`,
most parts are given the `TutorPanel` they belong to.

## From a card to new words

```mermaid
sequenceDiagram
    actor You
    participant Anki
    participant Panel as TutorPanel
    participant Writer as PassageWriter
    participant Tutor as Tutor and GeminiClient
    participant Google as Google Gemini
    participant Words as NewWordList and NewWordCards

    Anki->>Panel: question shown
    Panel->>Panel: find the card's word and its saved text
    opt no saved text and "Write texts automatically" is on, and you are not going through cards quickly
        Panel->>Writer: write_ahead
        Writer->>Tutor: write_passage, in the background
        Tutor->>Google: word, meaning, words you know
        Google-->>Tutor: English text, Chinese answer, readings
        Tutor-->>Writer: the text
        Note over Writer: If it has words you don't know, it may ask once more
        Writer->>Writer: save it
    end
    Note over Panel,Writer: The next card's text is written ahead too
    Anki->>Panel: answer shown
    Panel-->>You: the English text
    You->>Panel: type Chinese and click Check
    alt same as the model answer
        Panel->>Panel: correct, without a request
    else anything else
        Panel->>Tutor: check_answer, in the background
        Tutor->>Google: the texts and your answer
        Google-->>Tutor: verdict, mistakes, corrected sentence
        Tutor-->>Panel: the reply
        Panel->>Panel: Feedback checks it and adds pinyin
    end
    Panel->>Words: which words are new, and which have cards already?
    Words-->>Panel: words with readings and cards
    Panel-->>You: corrections, model answer and new words
    opt you click Add
        You->>Panel: add this word
        Panel->>Words: make the card
        Words->>Anki: new note
        Anki->>Panel: card redrawn, so its answer is shown again
    end
```

## Commits and versions

Messages are [conventional commits](https://www.conventionalcommits.org): the first line is
`type: what changed`, for example `fix: read 长 correctly`. On every push to `main`, GitHub checks this and
runs the tests ([`ci.yml`](../.github/workflows/ci.yml)). If all is well, it tags the new version:

| The biggest change since the last version | Example | Next version |
| --- | --- | --- |
| Something people rely on stops working: `!` before the colon | `feat!: need Anki 26.11` | v1.4.2 → v2.0.0 |
| `feat`: something new | `feat: read Cantonese aloud` | v1.4.2 → v1.5.0 |
| `fix` or `perf`: works better | `fix: unblur the whole word` | v1.4.2 → v1.4.3 |
| `build`, `chore`, `ci`, `docs`, `refactor`, `revert`, `style`, `test` | `docs: show the voice` | No new version |

Check your messages before you push with `python tools/conventional_commits.py check origin/main..HEAD`. A tag doesn't
publish anything: the version on AnkiWeb is uploaded by hand.

If the add-on changed, commit that first. Then run `python build.py` and commit what it changes, for example as
`build: version 1.5.0`. It works out the version from your messages and writes it in `manifest.json`. The panel shows it, and
copies installed from a file compare theirs with the one on GitHub. GitHub refuses to tag a version that isn't in `manifest.json`.

## Good to know

- **Threads.** Requests to Google run in threads of their own (`BackgroundTasks`). Results come back on
  Anki's main thread. A result for a card you have left is saved or dropped, never shown on the wrong card.
- **Reading aloud.** The voices run in a thread of their own and are kept in Anki's data folder, not in the
  add-on's: Windows can't replace a program that is in use, which would stop updates.
- **Loading.** The dictionaries take a second or two. They are loaded in the background when your profile
  opens, or else when first needed.
- **Your files.** `user_files/` holds the saved texts and today's request counts. Anki keeps it when the add-on is
  updated, and `build.py` leaves it out of the install file.
- **Imports.** Inside the package they must be relative (`from ..mandarin.cedict import Cedict`), because
  AnkiWeb installs the add-on in a folder with a number for a name.
- **Without Anki.** `mandarin`, `cantonese`, `gemini`, `practice`, `speech` and most of `collection` can be imported on their
  own. That is how the tests run.
