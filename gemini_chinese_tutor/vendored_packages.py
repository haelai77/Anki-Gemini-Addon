"""Lets the add-on import its own copies of other people's packages."""

from __future__ import annotations

import sys
from pathlib import Path


class VendoredPackages:
    """``with VendoredPackages(): import jieba`` takes jieba from the ``vendor`` folder.

    ``sys.path`` is put back afterwards, so other add-ons are unaffected.
    """

    FOLDER = Path(__file__).parent / "vendor"

    def __enter__(self) -> None:
        sys.path.insert(0, str(self.FOLDER))

    def __exit__(self, *_) -> None:
        sys.path.remove(str(self.FOLDER))
