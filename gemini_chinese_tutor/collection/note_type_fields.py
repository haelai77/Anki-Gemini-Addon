"""Which fields to read on each note type: worked out by itself, or chosen by you."""

from __future__ import annotations

from aqt import mw

from ..settings.settings import Settings
from .card_fields import ENTIRE_CARD, CardFields
from .field_detector import FieldDetector


class NoteTypeFields:
    """Remembers the fields of every note type, and what you chose with "Wrong word?"."""

    def __init__(self, detector: FieldDetector, settings: Settings) -> None:
        self._detector = detector
        self._settings = settings
        self._detected: dict[int, CardFields] = {}  # the add-on's guess for each note type
        self._in_use: dict[int, CardFields] = {}  # the same with your own choices

    def refresh(self) -> None:
        """Look again at note types without Chinese, in case you have added some since."""
        self._detected = {id_: fields for id_, fields in self._detected.items() if fields.word}
        self._in_use.clear()

    def fields_for(self, note_type_id: int) -> CardFields:
        """The fields to practise. They are empty if you stopped practising these cards."""
        note_type = mw.col.models.get(note_type_id)
        names = tuple(field["name"] for field in note_type["flds"])
        if not _is_current(self._in_use, note_type_id, names):
            if not _is_current(self._detected, note_type_id, names):
                self._detected[note_type_id] = self._detector.detect(mw.col, note_type)
            detected = self._detected[note_type_id]
            self._in_use[note_type_id] = (
                CardFields(detected.reader, names)
                if self.is_off(note_type_id)
                else detected.with_choice(*self.choice(note_type_id))
            )
        return self._in_use[note_type_id]

    def fields_even_if_off(self, note_type_id: int) -> CardFields:
        """The fields to read, even for cards you don't practise."""
        fields = self.fields_for(note_type_id)
        return self._detected[note_type_id] if self.is_off(note_type_id) else fields

    def read(self, note) -> tuple[str, str]:
        """The note's Chinese word, empty if it has none, and its meaning."""
        return self.fields_for(note.mid).read(note.fields)

    def word_of_entire_card(self, note) -> str:
        """The word to practise if you choose to send the entire card."""
        self.fields_for(note.mid)
        fields = self._detected[note.mid].with_choice(ENTIRE_CARD, None, any_language=True)
        return fields.read(note.fields)[0]

    def choice(self, note_type_id: int) -> list:
        """What you chose for this note type, as ``CardFields.with_choice`` takes it."""
        choice = (self._settings.get("card_fields") or {}).get(str(note_type_id))
        return choice if isinstance(choice, list) and len(choice) in (2, 3) else [None, None]

    def choose(self, note, choice: list) -> None:
        """Save your choice for this type of note, as ``CardFields.with_choice`` takes it."""
        before = self.choice(note.mid)
        choices = dict(self._settings.get("card_fields") or {})
        choices.pop(str(note.mid), None)
        if choice != [None, None]:
            # Choosing on a card that looks Japanese or Korean says that such cards count.
            if len(before) == 3 or self.fields_for(note.mid).is_other_language(note.fields):
                choice = [*choice, True]
            choices[str(note.mid)] = choice
        self._settings.put("card_fields", choices)

    def is_off(self, note_type_id: int) -> bool:
        """Whether you stopped practising this type of card."""
        return note_type_id in (self._settings.get("cards_off") or [])

    def switch_off(self, note_type_id: int, off: bool) -> None:
        """Stop practising this type of card, or start again."""
        others = [id_ for id_ in self._settings.get("cards_off") or [] if id_ != note_type_id]
        self._settings.put("cards_off", [*others, note_type_id] if off else others)


def _is_current(known: dict[int, CardFields], note_type_id: int, names: tuple[str, ...]) -> bool:
    """False if the note type hasn't been looked at, or its fields have changed since."""
    return note_type_id in known and known[note_type_id].names == names
