# panel

The panel beside the card. It follows the reviewer, carries out your clicks and sends the page what to
draw. Everything here needs Anki.

| File | Class | Job |
| --- | --- | --- |
| `tutor_panel.py` | `TutorPanel` | Follows the reviewer and holds all the parts |
| `panel_commands.py` | `PanelCommands` | Carries out clicks: the page's `gct:check:…` calls `_on_check` |
| `panel_state.py` | `PanelState` | Collects everything the page draws |
| `passage_writer.py` | `PassageWriter` | Has texts written: on request, and ahead of time for this card and the next, unless you go through cards quickly |
| `answer_checker.py` | `AnswerChecker` | Has your answers marked, and saves the corrections with the text |
| `retries.py` | `Retries` | Sends a request again when Google's limit per minute is over, if you asked for that |
| `read_aloud.py` | `ReadAloud` | Has a voice downloaded when you ask for it, makes the sound while you practise, and sends it to the page |
| `cantonese_version.py` | `CantoneseVersion` | The Cantonese version of the model answer, and whether it comes first |
| `new_word_list.py` | `NewWordList` | The new words in a text, and the cards you have for them |
| `background_tasks.py` | `BackgroundTasks` | Runs requests to Gemini while you carry on |
| `panel_dock.py` | `PanelDock` | The window part that holds the panel. Finds a place beside other add-ons' panels, and remembers where you put it |
| `panel_shortcut.py` | `PanelShortcut` | The keys that show and hide the panel, and the window to change them |
| `update_check.py` | `UpdateCheck` | Looks for a newer version when you ask |
| `model_adder.py` | `ModelAdder` | Shows Google's other models when you ask, and tries the one you choose before adding it |
| `panel_web_view.py` | `PanelWebView` | The web page in it, which may play sound |

## How a click is handled

`panel.js` sends `gct:<name>:<json>`. `PanelCommands.handle` calls `_on_<name>`, which changes something
and calls `TutorPanel.render`. That sends the whole of `PanelState.to_page` to `gct.render` in the page.

## Connections

This folder joins the others together: `mandarin`, `cantonese`, `gemini`, `collection`, `practice`,
`speech` and `settings`. Only `addon.py` uses it. Its page is in [`web`](../web/README.md).

## Where to start

- **A new button.** Send a command in `web/panel.js` and add an `_on_…` method in `panel_commands.py`.
- **Something new to show.** Add it in `panel_state.py` and draw it in `web/panel.js`.
- Work that waits for Google must go through `BackgroundTasks`, so that Anki doesn't freeze.
