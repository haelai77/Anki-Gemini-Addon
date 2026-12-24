# vendor

Other people's work, included so that the add-on needs nothing installed. Please don't edit it. The
licences are in [`licenses`](licenses).

| Item | What it is | Where it comes from | Licence |
| --- | --- | --- | --- |
| `jieba/` | Splits Chinese text into words | [jieba](https://github.com/fxsjy/jieba) 0.42.1 | MIT |
| `pypinyin/` | Pinyin of characters and phrases | [pypinyin](https://github.com/mozillazg/python-pinyin) 0.56.0 | MIT |
| `ToJyutping/` | Jyutping word list and the code to read it | [ToJyutping](https://github.com/CanCLID/ToJyutping) 3.2.0, with words from [rime-cantonese](https://github.com/rime/rime-cantonese) | BSD 2-Clause; the words CC BY 4.0 |
| `cedict.json` | Readings and meanings of Mandarin words | [CC-CEDICT](https://www.mdbg.net/chinese/dictionary?page=cc-cedict) | CC BY-SA 4.0 |
| `cedict_phrases.json` | One reading for each word | CC-CEDICT | CC BY-SA 4.0 |
| `common_readings.json` | The most common reading of characters that have several | Counted from jieba's word list, with CC-CEDICT's readings | CC BY-SA 4.0 |
| `cantonese.json` | Cantonese words, and simplified and traditional characters | [CC-Canto](https://cantonese.org/) and CC-CEDICT | CC BY-SA 4.0; CC-Canto itself is CC BY-SA 3.0 |

The licence of pypinyin-dict, which the main README lists as included, is there too.

## Connections

Use `with VendoredPackages():` from [`vendored_packages.py`](../vendored_packages.py) to import a package
from here. It takes this copy without changing what other add-ons import. `mandarin` and `cantonese` read the data files.

## Where to start

To refresh `cedict.json`, `cantonese.json` or `common_readings.json`, use the scripts in [`tools`](../../tools/README.md).
