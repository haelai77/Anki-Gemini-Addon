"""Convert the CC-CEDICT download into gemini_chinese_tutor/vendor/cedict.json.

Usage: python tools/build_dictionary.py cedict_1_0_ts_utf-8_mdbg.txt.gz
Source: https://www.mdbg.net/chinese/dictionary?page=cc-cedict (CC BY-SA 4.0)

Output: {"simplified": [["pīn yīn", "meaning; meaning"], ...]}, most useful entry first.
"""

import gzip
import json
import re
import sys
from pathlib import Path

TARGET = Path(__file__).parents[1] / "gemini_chinese_tutor" / "vendor" / "cedict.json"
LINE = re.compile(r"(\S+) (\S+) \[([^\]]*)\] /(.*)/$")
MARKS = {"a": "āáǎà", "e": "ēéěè", "i": "īíǐì", "o": "ōóǒò", "u": "ūúǔù", "ü": "ǖǘǚǜ"}


def tone_mark(syllable: str) -> str:
    syllable = syllable.replace("u:", "ü").replace("U:", "Ü").replace("v", "ü")
    match = re.fullmatch(r"([A-Za-zÜü]+)([1-5])", syllable)
    if not match:
        return syllable
    letters, tone = match[1], int(match[2])
    if tone == 5:
        return letters
    low = letters.lower()
    if "a" in low or "e" in low:
        at = low.index("a") if "a" in low else low.index("e")
    elif "ou" in low:
        at = low.index("o")
    else:
        vowels = [i for i, c in enumerate(low) if c in MARKS]
        if not vowels:
            return letters
        at = vowels[-1]
    marked = MARKS[low[at]][tone - 1]
    return letters[:at] + (marked.upper() if letters[at].isupper() else marked) + letters[at + 1 :]


def pinyin(text: str) -> str:
    return " ".join(tone_mark(s) for s in text.split())


def clean(definition: str) -> str:
    # 機會|机会[ji1 hui4] -> 机会 (jī huì)
    definition = re.sub(r"[^\s|\[\]()/,;]+\|([^\s|\[\]()/,;]+)", r"\1", definition)
    return re.sub(r"\s?\[([^\]]+)\]", lambda m: f" ({pinyin(m[1])})", definition)


def rank(entry: list[str]) -> tuple:
    reading, meaning = entry
    minor = meaning.startswith(("surname ", "variant of", "old variant", "see ", "used in "))
    return reading[:1].isupper(), minor


def main(source: str) -> None:
    words: dict[str, list[list[str]]] = {}
    with gzip.open(source, "rt", encoding="utf-8") as f:
        for line in f:
            match = LINE.match(line.strip())
            if line.startswith("#") or not match:
                continue
            _, simplified, reading, definitions = match.groups()
            kept = [clean(d) for d in definitions.split("/") if d and not d.startswith("CL:")]
            entries = words.setdefault(simplified, [])
            if not kept:
                continue
            same = next((e for e in entries if e[0] == pinyin(reading)), None)
            if same:
                same[1] += "; " + "; ".join(kept)
            else:
                entries.append([pinyin(reading), "; ".join(kept)])
    words = {w: sorted(e, key=rank) for w, e in words.items() if e}
    TARGET.write_text(json.dumps(words, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(len(words), "words,", round(TARGET.stat().st_size / 1e6, 1), "MB")


if __name__ == "__main__":
    main(sys.argv[1])
