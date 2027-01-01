# settings

Reads and saves your settings, which Anki stores for the add-on.

| File | Class | Job |
| --- | --- | --- |
| `settings.py` | `Settings` | `get` and `put` a setting by name. Also knows the add-on's folder name |
| `addon_version.py` | `AddonVersion` | Which version this is, and which one is the newest on GitHub |
| `install_count.py` | `InstallCount` | Counts a new install, once |

The names and their first values are in [`config.json`](../config.json). [`config.md`](../config.md)
explains them, and Anki shows that text in the add-on's Config window.

## How installs are counted

GitHub shows in public how often a file in a release was downloaded. So the add-on downloads
`installed.txt` from the release `installs` the first time Anki starts with it, and then writes
`user_files/counted.txt`. Anki keeps that folder in an update, so updates are not counted. Don't delete or rename that
release: the count would start again from 0.

## Connections

It uses no other folder. `collection`, `panel` and `addon.py` use it.

## Where to start

For a new setting, add it to `config.json` and `config.md`. If the page may change it, also add its name to
`SETTINGS` in `panel/panel_commands.py`. Don't write out the add-on's folder name in code: AnkiWeb replaces it with a number,
so use `Settings.ADDON`.
