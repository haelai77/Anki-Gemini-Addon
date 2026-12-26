# practice

The exercise itself: the text you translate, your answer and its corrections. Nothing here needs Anki.

| File | Class | Job |
| --- | --- | --- |
| `practice_session.py` | `PracticeSession` | What you are doing with the card on screen: its word, text, answer, feedback and errors. Saves your work with the text |
| `hints.py` | `Hints` | Gives away the model answer a little at a time |
| `passage_store.py` | `PassageStore` | Keeps the last five texts of each note, in `user_files/passages.json` |
| `review_pace.py` | `ReviewPace` | Notices when you go through cards too quickly to practise |
| `answer_comparer.py` | `AnswerComparer` | Finds what changed between your answer and the corrected one |
| `feedback.py` | `Feedback` | Checks Gemini's marking against itself and makes it ready to show |

A text is a dictionary, saved as Gemini gave it: `english`, `chinese`, `model`, `readings`, perhaps
`cantonese`, the `word` it was written for, the words you `added` from it, and your `work` on it: your answer, its corrections and the hints you took.

## Connections

It uses [`mandarin`](../mandarin/README.md) for pinyin and [`gemini`](../gemini/README.md) for the names of
models. `panel` uses it.

## Where to start

- **Hints give away too much or too little.** Change the numbers at the top of `hints.py`.
- **Texts in advance pause too soon or too late.** Change the two numbers at the top of `review_pace.py`.
- **Corrections are highlighted in the wrong place.** See `changes` in `answer_comparer.py`.
- **The verdict and the list of mistakes disagree.** See `_checked_verdict` in `feedback.py`.
