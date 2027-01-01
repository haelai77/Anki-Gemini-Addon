"""Checks commit messages, and works out the next version and what is new in it from them.

    python tools/conventional_commits.py check origin/main..HEAD
    python tools/conventional_commits.py next-version
    python tools/conventional_commits.py latest-version
    python tools/conventional_commits.py notes v1.4.0
"""

from __future__ import annotations

import re
import subprocess
import sys

TYPES = "build chore ci docs feat fix perf refactor revert style test".split()
FIRST_LINE = re.compile(rf"({'|'.join(TYPES)})(\([\w./ -]+\))?(!)?: (\S.*)")
FIRST_VERSION = "v1.0.0"
HELP = f"""Write the first line as "type: what changed", for example "fix: read 长 correctly".
Types: {", ".join(TYPES)}. Add ! before the colon if something people rely on stops working."""
INSTALL = (  # GitHub shows every line break of a release's notes
    "**If you installed it from AnkiWeb**, Anki offers you the update once it is there. Don't install the file below "
    "as well, or you get the add-on twice.\n\n"
    "**If you installed it from a file**, download `gemini_chinese_tutor.ankiaddon` below and double-click it."
)


def is_conventional(message: str) -> bool:
    return bool(FIRST_LINE.fullmatch(message.strip().split("\n")[0]))


def next_version(latest: str | None, messages: list[str]) -> str | None:
    """The version after ``latest``, such as "v1.2.0". None if no message changes the add-on."""
    if latest is None:
        return FIRST_VERSION
    major, minor, patch = map(int, latest[1:].split("."))
    headers = [FIRST_LINE.fullmatch(message.strip().split("\n")[0]) for message in messages]
    types = {header[1] for header in headers if header}
    if any(header and header[3] for header in headers) or any(
        re.search(r"^BREAKING[ -]CHANGE: ", message, re.M) for message in messages
    ):
        return f"v{major + 1}.0.0"
    if "feat" in types:
        return f"v{major}.{minor + 1}.0"
    if types & {"fix", "perf"}:
        return f"v{major}.{minor}.{patch + 1}"
    return None


def release_notes(messages: list[str]) -> str:
    """What is new, for the people who use the add-on: only what changes the version."""
    changes: dict[str, list[str]] = {"Please note": [], "New": [], "Better": []}
    for message in messages:
        header = FIRST_LINE.fullmatch(message.strip().split("\n")[0])
        if header and (header[3] or header[1] in ("feat", "fix", "perf")):
            kind = "Please note" if header[3] else "New" if header[1] == "feat" else "Better"
            changes[kind].append(f"- {header[4][0].upper()}{header[4][1:]}")
    lists = ["\n".join([f"**{kind}**", "", *lines]) for kind, lines in changes.items() if lines]
    return "\n\n".join([*lists, INSTALL])


def _git(*arguments: str) -> str:
    done = subprocess.run(["git", *arguments], capture_output=True, check=True, encoding="utf-8")
    return done.stdout


def _messages(commits: str) -> list[str]:
    """The messages of a range of commits. Not of merges, because git writes those."""
    return [m.strip() for m in _git("log", "--no-merges", "--format=%B%x00", commits).split("\0") if m.strip()]


def _latest_version(commit: str = "HEAD") -> str | None:
    tags = _git("tag", "--merged", commit, "--list", "v*", "--sort=-version:refname").split()
    return next((tag for tag in tags if re.fullmatch(r"v\d+\.\d+\.\d+", tag)), None)


def current_version() -> str:
    """The version of the last commit, which GitHub tags once it is pushed."""
    latest = _latest_version()
    return next_version(latest, _messages(f"{latest}..HEAD") if latest else []) or latest


def main(command: str, commits: str = "HEAD") -> int:
    if command == "check":
        wrong = [m.split("\n")[0] for m in _messages(commits) if not is_conventional(m)]
        for line in wrong:
            print(f"Not a conventional commit: {line}")
        if wrong:
            print(HELP)
        return 1 if wrong else 0
    if command == "latest-version":
        print(_latest_version() or "")
        return 0
    if command == "notes":
        before = _latest_version(f"{commits}^")
        print(release_notes(_messages(f"{before}..{commits}" if before else commits)))
        return 0
    latest = _latest_version()
    print(next_version(latest, _messages(f"{latest}..HEAD") if latest else []) or "")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(*sys.argv[1:]))
