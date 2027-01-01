#!/usr/bin/env bash
# Publishes a new version on GitHub if the add-on changed. GitHub runs this after the tests: see "Commits and
# versions" in docs/ARCHITECTURE.md. If an earlier run stopped halfway, this one finishes its release.
set -euo pipefail
cd "$(dirname "$0")/.."
package=gemini_chinese_tutor.ankiaddon

git fetch --quiet --tags origin main
if [ "$(git rev-parse HEAD)" != "$(git rev-parse origin/main)" ]; then
  echo "There is a newer push. Its own run makes the release."
  exit 0
fi

version="$(python3 tools/conventional_commits.py next-version)"
if [ -n "$version" ]; then
  # Under the name of whoever wrote the last change.
  GIT_AUTHOR_NAME="$(git log -1 --format=%an)" GIT_AUTHOR_EMAIL="$(git log -1 --format=%ae)"
  export GIT_AUTHOR_NAME GIT_AUTHOR_EMAIL GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
  python3 build.py
  git add "$package" gemini_chinese_tutor/manifest.json
  git diff --cached --quiet || git commit --quiet -m "build: version ${version#v}"
  git tag "$version"
  git push --quiet --atomic origin HEAD:main "$version"  # both or neither
else
  version="$(python3 tools/conventional_commits.py latest-version)"
  echo "Nothing in the add-on changed since $version."
fi

if gh release view "$version" > /dev/null 2>&1; then
  echo "$version is released already."
  exit 0
fi
folder="$(mktemp -d)"
git show "$version:$package" > "$folder/$package"
python3 tools/conventional_commits.py notes "$version" > "$folder/notes.md"
gh release create "$version" "$folder/$package" --verify-tag --title "Version ${version#v}" --notes-file "$folder/notes.md"
echo "Released $version. Now upload $package to AnkiWeb by hand."
