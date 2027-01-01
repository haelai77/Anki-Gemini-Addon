# tests

Checks for everything that works without Anki. Run them from the top folder of the repository:

```
python -m unittest discover -s tests                        # all of them
python -m unittest tests.mandarin.test_pinyin_annotator     # one file
```

They need the `requests` package, but they never contact Google. Loading the dictionaries takes a few seconds.

| Item | What it checks |
| --- | --- |
| `mandarin/` | Pinyin, look-ups and the HTML with pinyin above it |
| `cantonese/` | Jyutping, look-ups and changing characters |
| `gemini/` | Requests, falling back to another model, limits and prompts |
| `collection/` | Finding fields, known words, your level and the cards you have |
| `practice/` | Comparing answers, corrections, saved texts and how quickly you review |
| `speech/` | What the voices are told to say, and their download |
| `settings/` | Comparing version numbers, and counting an install once |
| `test_conventional_commits.py` | The check of commit messages, and the next version |
| `dictionaries.py` | The dictionary tools, made once and shared by all tests |
| `collection/example_words.py`, `collection/fake_collection.py` | Words and a small made-up collection for the tests |

The folders match those in [`gemini_chinese_tutor`](../docs/ARCHITECTURE.md), and each file tests the class it is named after.
`panel`, `settings.py` and `addon.py` need Anki, so they have no tests here: try those changes in Anki.
Running a voice needs its download, so listen to that in Anki too.

## Where to start

A wrong reading or meaning is the most common thing to fix. Add the sentence to the test first, see it fail,
then change the rule.
