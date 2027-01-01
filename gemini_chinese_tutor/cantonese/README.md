# cantonese

Jyutping for a Cantonese text, and the meaning of a word. Like the pinyin, it comes from dictionaries
and rules, not from AI. Texts are kept in traditional characters; simplified ones are only for showing.

| File | Class | Job |
| --- | --- | --- |
| `cantonese.py` | `Cantonese` | Makes one of each tool below |
| `cantonese_dictionary.py` | `CantoneseDictionary` | Words and meanings, and changing between simplified and traditional |
| `jyutping_annotator.py` | `JyutpingAnnotator` | Reads a whole text |
| `jyutping_rules.py` | `JyutpingRules` | Tables for what the word list gets wrong or leaves open |
| `cantonese_cleaner.py` | `CantoneseCleaner` | Puts right simplified characters and jyutping that Gemini wrote |
| `cantonese_detector.py` | `CantoneseDetector` | Tells whether an answer is in Cantonese, unless you practise only that |
| `answer_script.py` | `AnswerScript` | Shows corrections of an answer in the characters you typed |
| `cantonese_lookup.py` | `CantoneseLookup` | What the popup says about a word |

## Connections

It borrows `Syllable`, `RubyRenderer` and `Cedict` from [`mandarin`](../mandarin/README.md), and its data
comes from [`vendor`](../vendor/README.md). `panel` uses it when you practise Cantonese
or both, and `practice` when an answer is in Cantonese.

## Where to start

If an answer is taken for the wrong language, add the sentence to `tests/cantonese/test_cantonese_detector.py`
and the word to `cantonese_detector.py`.

A wrong reading is put right in `jyutping_rules.py`: whole words in `WORDS`, single characters in `ALONE`
(only when they stand alone) or `ALWAYS`. The last rule that fits wins. Add the sentence to
`tests/cantonese/test_jyutping_annotator.py`.
