# tools

Scripts that rebuild the dictionary files in `gemini_chinese_tutor/vendor`. You only need them to refresh the
data. The add-on doesn't use them.

| File | Makes | From |
| --- | --- | --- |
| `build_dictionary.py` | `cedict.json` | The [CC-CEDICT](https://www.mdbg.net/chinese/dictionary?page=cc-cedict) download |
| `build_cantonese.py` | `cantonese.json` | The [CC-Canto](https://cantonese.org/download.html) and CC-CEDICT downloads |
| `build_common_readings.py` | `common_readings.json` | jieba's word counts and the add-on's own pinyin rules |

## Connections

`mandarin/cedict.py` reads `cedict.json` and `common_readings.json`, and `cantonese/cantonese_dictionary.py` reads `cantonese.json`. If you change
the shape of a file, change its reader too.

## Where to start

Download the sources. Then run these from the top folder of the repository:

```
python tools/build_dictionary.py cedict_1_0_ts_utf-8_mdbg.txt.gz
python tools/build_cantonese.py cccanto-webdist.txt cedict_1_0_ts_utf-8_mdbg.txt.gz
python tools/build_common_readings.py
python -m unittest discover -s tests
```

The tests check the pinyin rules against the new dictionary. To rebuild the install file, run `python build.py`.
