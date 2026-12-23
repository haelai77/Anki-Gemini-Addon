"""Creates gemini_chinese_tutor.ankiaddon, which Anki installs on double-click."""

import zipfile
from pathlib import Path

ROOT = Path(__file__).parent
SOURCE = ROOT / "gemini_chinese_tutor"
SKIP = {"__pycache__", "meta.json", "user_files"}  # the last two hold your key and texts

target = ROOT / "gemini_chinese_tutor.ankiaddon"
with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
    for path in sorted(SOURCE.rglob("*")):
        relative = path.relative_to(SOURCE)
        if path.is_file() and not SKIP & set(relative.parts):
            z.write(path, relative.as_posix())
print(target.name, f"{target.stat().st_size / 1e6:.1f} MB")
