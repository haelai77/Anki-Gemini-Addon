"""Creates gemini_chinese_tutor.ankiaddon, which Anki installs on double-click."""

import zipfile
from pathlib import Path

ROOT = Path(__file__).parent
SOURCE = ROOT / "gemini_chinese_tutor"
PRIVATE = {"meta.json", "user_files"}  # these hold your key and texts
SKIP = PRIVATE | {"__pycache__", "README.md"}  # the READMEs are for reading the code

target = ROOT / "gemini_chinese_tutor.ankiaddon"
with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as package:
    for path in sorted(SOURCE.rglob("*")):
        relative = path.relative_to(SOURCE)
        if path.is_file() and not SKIP & set(relative.parts):
            package.write(path, relative.as_posix())
    for name in ("LICENSE", "NOTICE"):  # whoever passes the add-on on has to keep these
        package.write(ROOT / name, name)
print(target.name, f"{target.stat().st_size / 1e6:.1f} MB")
