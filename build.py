"""Creates gemini_chinese_tutor.ankiaddon, which Anki installs on double-click.

Commit your change first: the messages say which version this is.
"""

import json
import subprocess
import zipfile
from pathlib import Path

from tools.conventional_commits import current_version

ROOT = Path(__file__).parent
SOURCE = ROOT / "gemini_chinese_tutor"
PRIVATE = {"meta.json", "user_files"}  # these hold your key and texts
SKIP = PRIVATE | {"__pycache__", "README.md"}  # the READMEs are for reading the code

# GitHub tags the versions, so get its tags. Without internet, the ones that are here have to do.
subprocess.run(["git", "fetch", "--tags", "--quiet"], cwd=ROOT, check=False)
manifest = SOURCE / "manifest.json"
about = json.loads(manifest.read_text(encoding="utf-8"))
about["human_version"] = current_version().removeprefix("v")
manifest.write_text(json.dumps(about, indent=4) + "\n", encoding="utf-8", newline="\n")

target = ROOT / "gemini_chinese_tutor.ankiaddon"
with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as package:
    for path in sorted(SOURCE.rglob("*")):
        relative = path.relative_to(SOURCE)
        if path.is_file() and not SKIP & set(relative.parts):
            package.write(path, relative.as_posix())
    for name in ("LICENSE", "NOTICE"):  # whoever passes the add-on on has to keep these
        package.write(ROOT / name, name)
print(target.name, about["human_version"], f"{target.stat().st_size / 1e6:.1f} MB")
