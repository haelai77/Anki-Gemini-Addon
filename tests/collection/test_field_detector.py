import unittest

from gemini_chinese_tutor.collection.field_detector import FieldDetector
from tests.collection.example_words import WORDS
from tests.dictionaries import FIELD_READER, MANDARIN

guess = FieldDetector(MANDARIN.cedict, FIELD_READER).guess


def picked(names, notes, type_name=""):
    """The names of the first-choice fields."""
    found = guess(names, notes, type_name)
    return tuple(names[places[0]] if places else None for places in (found.word, found.meaning))


class WhichField(unittest.TestCase):
    def test_common_layouts(self):
        for names, columns, expected in [
            (("Hanzi", "Pinyin", "Meaning"), (0, 2, 3), ("Hanzi", "Meaning")),
            (("Front", "Back"), (0, 3), ("Front", "Back")),
            (("Front", "Back"), (3, 0), ("Back", "Front")),
            (("Traditional", "Simplified", "English"), (1, 0, 3), ("Simplified", "English")),
            (("Field 1", "Field 2", "Field 3"), (1, 0, 3), ("Field 2", "Field 3")),
            (("Sentence", "Sentence English", "Word", "Definition"), (5, 6, 0, 3), ("Word", "Definition")),
            (("Example", "Translation", "Key", "Gloss", "MW"), (5, 6, 0, 3, 4), ("Key", "Gloss")),
            (("a", "b", "c", "d", "e"), (4, 5, 6, 2, 0), ("e", "c")),
            (("Kelime", "Okunuş", "Anlam"), (0, 2, 3), ("Kelime", "Anlam")),
        ]:
            with self.subTest(names=names, columns=columns):
                self.assertEqual(picked(names, [[w[c] for c in columns] for w in WORDS]), expected)

    def test_everything_in_one_field(self):
        notes = [[f"<b>{w[0]}</b><br>{w[2]}", w[3]] for w in WORDS]
        self.assertEqual(guess(("Front", "Back"), notes).read(notes[0]), ("学习", "to study"))

    def test_basic_cards_facing_both_ways(self):
        notes = [[w[0], w[3]] for w in WORDS[:5]] + [[w[3], w[0]] for w in WORDS[5:]]
        found = guess(("Front", "Back"), notes)
        self.assertEqual([found.read(n) for n in notes], [(w[0], w[3]) for w in WORDS])

    def test_other_subjects_are_left_alone(self):
        found = guess(("Front", "Back"), [[w[0], w[3]] for w in WORDS])
        self.assertEqual(found.read(["What does 气 mean in Chinese medicine?", "Energy"]), ("", ""))
        self.assertEqual(found.read(["Capital of France", "Paris"]), ("", ""))

    def test_english_and_chinese_in_the_same_field(self):
        for name, card in {
            "word, then a sentence on the back": lambda w: [w[0], f"{w[3]}<br>{w[5]}"],
            "sentence before the word": lambda w: [w[3], f"{w[5]}<br>{w[0]}"],
            "pinyin before the word": lambda w: [w[3], f"{w[2]}<br>{w[0]}"],
            "English before the word": lambda w: [f"{w[3]} {w[0]}", w[2]],
            "word in brackets": lambda w: [f"{w[3]} ({w[0]})", w[2]],
            "word and meaning in one field": lambda w: [f"{w[0]} - {w[3]}", w[5]],
            "word inside a question": lambda w: [f"What does {w[0]} mean?", w[3]],
            "with a label": lambda w: [w[3], f"Chinese: {w[0]}"],
        }.items():
            with self.subTest(name):
                notes = [card(w) for w in WORDS]
                read = map(guess(("Front", "Back"), notes).read, notes)
                for (word, meaning), w in zip(read, WORDS):
                    self.assertEqual(word, w[0])
                    self.assertTrue(meaning.startswith(w[3]), meaning)

    def test_sentence_cards_have_no_word(self):
        self.assertEqual(picked(("Front", "Back"), [[w[5], w[6]] for w in WORDS])[0], None)

    def test_japanese_and_korean_decks(self):
        japanese = [["学校", "がっこう", "school"], ["先生", "せんせい", "teacher"], ["電話", "でんわ", "phone"]]
        self.assertEqual(guess(("Expression", "Reading", "Meaning"), japanese).word, ())
        self.assertEqual(guess(("Kanji", "Keyword"), [["日", "sun"], ["月", "moon"]]).word, ())
        self.assertEqual(guess(("A", "B"), [["学校", "학교"], ["先生", "선생"]]).word, ())

    def test_chinese_explained_in_japanese_or_korean(self):
        for meanings in (["勉強する", "友だち", "ほん"], ["공부하다", "친구", "책"]):
            notes = [[w[0], w[2], m] for w, m in zip(WORDS, meanings)]
            found = guess(("Front", "Reading", "Back"), notes)
            self.assertEqual([found.read(n) for n in notes], [(n[0], n[2]) for n in notes])

    def test_no_notes(self):
        self.assertEqual(guess(("Front", "Back"), []).word, ())
