# practice

The exercise itself: the text you translate, your answer and its corrections. Nothing here needs Anki.

| File | Class | Job |
| --- | --- | --- |
| `practice_session.py` | `PracticeSession` | What you are doing with the card on screen: its word, text, feedback and errors |
| `passage_store.py` | `PassageStore` | Keeps the last five texts of each note, in `user_files/passages.json` |
| `answer_comparer.py` | `AnswerComparer` | Finds what changed between your answer and the corrected one |
| `feedback.py` | `Feedback` | Checks Gemini's marking against itself and makes it ready to show |

A text is a dictionary, saved as Gemini gave it: `english`, `chinese`, `model`, `readings`, perhaps
`cantonese`, the `word` it was written for, and the words you `added` from it.

## Connections

It uses [`mandarin`](../mandarin/README.md) for pinyin and [`gemini`](../gemini/README.md) for the names of
models. `panel` uses it.

## Where to start

- **Corrections are highlighted in the wrong place.** See `changes` in `answer_comparer.py`.
- **The verdict and the list of mistakes disagree.** See `_checked_verdict` in `feedback.py`.
