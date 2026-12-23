"""Translation practice beside your cards, with dictionary-based pinyin."""

try:
    from aqt import mw
except ImportError:  # the tests import single modules without Anki
    mw = None

if mw is not None:
    from . import main

    main.setup()
