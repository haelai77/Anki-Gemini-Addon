# mandarin

Pinyin for a text, and the meaning of a word. Everything here comes from dictionaries and hand-written
rules, never from AI. Where they can't tell, the reading is marked as a guess and shown in orange.

| File | Class | Job |
| --- | --- | --- |
| `mandarin.py` | `Mandarin` | Makes one of each tool below, sharing one dictionary |
| `cedict.py` | `Cedict` | The CC-CEDICT data: readings and meanings, and which reading is most common. Loaded when first needed |
| `word_reader.py` | `WordReader` | Splits a text into words and reads one word |
| `pinyin_rules.py` | `PinyinRules` | Tables and rules for what the dictionaries get wrong or can't decide |
| `pinyin_annotator.py` | `PinyinAnnotator` | Reads a whole text, and uses the readings Gemini chose |
| `syllable.py` | `Syllable` | One character with its reading. Also says what counts as a Chinese character |
| `pinyin_spelling.py` | `PinyinSpelling` | Tone marks, tone numbers, and whether something is pinyin at all |
| `pinyin_cleaner.py` | `PinyinCleaner` | Removes pinyin that Gemini wrote itself |
| `er_ending.py` | `ErEnding` | Takes the northern 儿 off words such as 一会儿, for southern Mandarin |
| `ruby_renderer.py` | `RubyRenderer` | HTML with the reading above each character |
| `word_lookup.py` | `WordLookup` | What the popup says about a word |

## How a character gets its pinyin

1. `WordReader` splits the text into words with jieba.
2. It looks each word up in the tables of `PinyinRules`, then in the two dictionaries. A character on
   its own is settled by `PinyinRules.for_character`.
3. `PinyinRules.for_text` corrects characters that depend on more than the words next door.
4. The readings Gemini chose settle what is still a guess. For the few characters in `DOUBTED`, such as
   得 and 还, Gemini may also question the usual reading, which is then shown in orange.

## Connections

It uses the data and packages in [`vendor`](../vendor/README.md) and no other folder. `cantonese`,
`collection`, `practice` and `panel` all use it.

## Where to start

- **A word has the wrong pinyin.** Add it to `OVERRIDES` or `EVERYDAY` in `pinyin_rules.py`.
- **It depends on the sentence.** Add a pattern to `_CONTEXT`, or to `_UNLESS` if only the words next
  door matter.
- Put the sentence in `tests/mandarin/test_pinyin_annotator.py` either way.
