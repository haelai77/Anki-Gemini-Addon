"""Make gemini_chinese_tutor/vendor/cantonese.json from CC-Canto and CC-CEDICT.

Usage: python tools/build_cantonese.py cccanto-webdist.txt cedict_1_0_ts_utf-8_mdbg.txt.gz
Sources: https://cantonese.org/download.html (CC BY-SA 3.0)
         https://www.mdbg.net/chinese/dictionary?page=cc-cedict (CC BY-SA 4.0)

Output:
  "words": {"traditional": [["jyut6 ping3", "meaning; meaning"], ...]}
  "simplified": {"traditional character": "simplified character"}
  "traditional": {"simplified character": "traditional character"}, and the same for whole words
      that would come out wrong character by character
  "only_simplified": the characters that are hardly ever used in traditional text
"""

import gzip
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

TARGET = Path(__file__).parents[1] / "gemini_chinese_tutor" / "vendor" / "cantonese.json"
CANTO = re.compile(r"(\S+) (\S+) \[[^\]]*\] \{([^}]*)\} /(.*)/")
CANTONESE = "揾晒吓着"  # look simplified, but normal in Cantonese: 唔該晒
CEDICT = re.compile(r"(\S+) (\S+) \[[^\]]*\] /(.*)/$")


def main(canto: str, cedict: str) -> None:
    words: dict[str, list[list[str]]] = {}
    for line in Path(canto).read_text(encoding="utf-8").splitlines():
        if match := CANTO.match(line):
            word, _, reading, meanings = match.groups()
            meaning = "; ".join(m.strip() for m in meanings.split("/") if m.strip())
            entry = [reading.strip().lower(), meaning]
            if meaning and entry not in words.setdefault(word, []):
                words[word].append(entry)

    pairs = []
    with gzip.open(cedict, "rt", encoding="utf-8") as lines:
        for line in lines:
            if match := CEDICT.match(line):
                old, new, meaning = match.groups()
                if len(old) == len(new) and "variant of" not in meaning:
                    pairs.append((old, new))

    # The usual partner of each character, counted over all words.
    simplified, traditional = defaultdict(Counter), defaultdict(Counter)
    for old, new in pairs:
        for a, b in zip(old, new):
            simplified[a][b] += 1
            traditional[b][a] += 1
    to_new = {a: c.most_common(1)[0][0] for a, c in simplified.items()}
    to_old = {b: c.most_common(1)[0][0] for b, c in traditional.items()}
    to_new = {a: b for a, b in to_new.items() if a != b}
    to_old = {b: a for b, a in to_old.items() if a != b}
    for b in CANTONESE:
        to_old.pop(b, None)
    only = [b for b in to_old if traditional[b][b] < 0.05 * sum(traditional[b].values())]
    for old, new in pairs:
        if len(new) > 1 and "".join(to_old.get(c, c) for c in new) != old:
            to_old.setdefault(new, old)

    data = {"words": words, "simplified": to_new, "traditional": to_old}
    data["only_simplified"] = "".join(sorted(only))
    TARGET.write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n"
    )
    print(f"{len(words)} words, {len(to_new)} characters, {TARGET.stat().st_size / 1e6:.1f} MB")


main(*sys.argv[1:])
