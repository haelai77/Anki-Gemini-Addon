# web

What runs in the web pages: the panel, and the popup for Chinese words.

| File | Job |
| --- | --- |
| `panel.js` | Draws the panel. Python calls `gct.render(state)`; clicks go back as `gct:<name>:<json>` |
| `panel.css` | How the panel looks |
| `hover.js` | The popup when you point at a Chinese word, on your cards, in the panel and in the box you type in |

## Connections

`panel/panel_state.py` makes the state that `panel.js` draws, and `panel/panel_commands.py` answers its
commands. `hover.js` asks for a word with `gct:look`; on a card, `addon.py` answers. `addon.py` also lets
Anki's pages load these files.

Strings whose names end in `_html` were made safe by Python. Everything else goes in as plain text.

## Where to start

To change the layout, start with the HTML at the top of `panel.js`. To change what is shown, look for
its name in `panel.js` and in `panel/panel_state.py`.
