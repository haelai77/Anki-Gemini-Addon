"""Make gemini_chinese_tutor/vendor/common_readings.json: the most common reading of a character.

Usage: python tools/build_common_readings.py
Run it after build_dictionary.py, or after changing the rules in mandarin/pinyin_rules.py.

jieba's word list says how often each word is used, and the add-on knows how the words are read. Adding
that up shows that 落 is nearly always luò (落后, 角落) and seldom là. A character on its own counts as
unknown, unless the add-on is sure how it is read.

Output: {"落": "luò", ...}. Characters without one clear winner, such as 长, are left out.
"""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))

from gemini_chinese_tutor.mandarin.mandarin import Mandarin  # noqa: E402
from gemini_chinese_tutor.mandarin.pinyin_rules import PinyinRules  # noqa: E402
from gemini_chinese_tutor.mandarin.word_reader import jieba  # noqa: E402

TARGET = ROOT / "gemini_chinese_tutor" / "vendor" / "common_readings.json"
CLEAR_WINNER = 0.7  # of all uses, the unknown ones included
FEWEST_USES = 300  # fewer than this say little
UNKNOWN = ("", False)


def main() -> None:
    mandarin = Mandarin()
    several = {
        char
        for char, entries in mandarin.cedict.entries.items()
        if len(char) == 1 and len({pinyin.lower() for pinyin, _ in entries}) > 1
    }
    uses: dict[str, Counter] = defaultdict(Counter)
    jieba.initialize()
    for word, count in jieba.dt.FREQ.items():
        if not count or several.isdisjoint(word):
            continue
        if len(word) == 1:
            readings = [PinyinRules.SINGLE.get(word, UNKNOWN)]
        else:  # mostly names if the dictionaries don't have it, so leave those out
            readings = mandarin.word_reader.look_up(word) or []
        for char, (pinyin, sure) in zip(word, readings):
            if char in several:
                uses[char][pinyin if sure else ""] += count

    common = {}
    for char, counts in sorted(uses.items()):
        pinyin, count = counts.most_common(1)[0]
        if pinyin and count >= max(FEWEST_USES, CLEAR_WINNER * sum(counts.values())):
            common[char] = pinyin
    TARGET.write_text(json.dumps(common, ensure_ascii=False, indent=0) + "\n", "utf-8", newline="\n")
    print(f"{len(common)} of {len(several)} characters have one clear winner")


if __name__ == "__main__":
    main()
