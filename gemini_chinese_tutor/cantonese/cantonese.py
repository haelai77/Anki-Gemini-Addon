"""The Cantonese tools, joined up."""

from __future__ import annotations

from ..mandarin.cedict import Cedict
from ..mandarin.ruby_renderer import RubyRenderer
from .answer_script import AnswerScript
from .cantonese_cleaner import CantoneseCleaner
from .cantonese_dictionary import CantoneseDictionary
from .cantonese_lookup import CantoneseLookup
from .jyutping_annotator import JyutpingAnnotator


class Cantonese:
    """One of each tool, sharing the dictionaries.

    Texts are kept in traditional characters. ``simplified`` only changes what is shown.
    """

    def __init__(self, cedict: Cedict) -> None:
        self.dictionary = CantoneseDictionary(cedict)
        self.annotator = JyutpingAnnotator(self.dictionary)
        self.cleaner = CantoneseCleaner(self.dictionary)
        self.lookup = CantoneseLookup(cedict, self.dictionary, self.annotator)

    def load(self) -> None:
        """This takes a second or two, so do it before it is needed."""
        self.dictionary.load()
        self.annotator.load()

    def shown(self, text: str, simplified: bool) -> str:
        """``text`` in the characters you chose."""
        return self.dictionary.simplified(text) if simplified else text

    def ruby_html(self, text: str, simplified: bool, dropped=None, **marks) -> str:
        """The text with jyutping above it. ``RubyRenderer.render`` explains the rest."""
        renderer = RubyRenderer(lambda text: self.annotator.annotate(text, simplified))
        return renderer.render(text, dropped, **marks)

    def script_of(self, answer: str) -> AnswerScript:
        """For showing the corrections of ``answer``."""
        return AnswerScript(self, answer)
