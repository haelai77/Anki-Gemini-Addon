import unittest

from gemini_chinese_tutor.speech.cantonese_sounds import CantoneseSounds
from gemini_chinese_tutor.speech.spoken_cantonese import SpokenCantonese
from tests.dictionaries import CANTONESE

text = SpokenCantonese(CANTONESE)


def written(sound):
    """Its parts and its tone, counted as in jyutping."""
    return " ".join([*filter(None, sound.names), *(str(t - 4) for t in dict.fromkeys(sound.tones))])


def heard(speech):
    """What the voice says, a string for each sentence."""
    return [", ".join(map(written, sentence.sounds)) for sentence in speech.sentences]


class OfText(unittest.TestCase):
    def test_says_the_jyutping_that_is_shown(self):
        self.assertEqual(
            heard(text.of_text("我喺香港住。")),
            ["ng o 5, h ai 2, h oeng 1, g ong 2, z yu 6, . 0"],
        )

    def test_a_character_with_two_readings(self):
        self.assertIn("ng an 4, h ong 4", heard(text.of_text("我去銀行。"))[0])
        self.assertIn("h aang 4, l ou 6", heard(text.of_text("我行路去。"))[0])

    def test_sentences_and_pauses(self):
        found = heard(text.of_text("你好！唔該，畀杯水我"))
        self.assertEqual([sentence[-3] for sentence in found], ["!", "."])
        self.assertEqual(found[1].count(", 0"), 1)
        self.assertEqual(heard(text.of_text("……。")), [])

    def test_numbers(self):
        for digits, characters in (
            ("下晝3點", "下晝三點"), ("我有2個妹妹", "我有兩個妹妹"), ("2號", "二號"),
            ("30000蚊", "三萬蚊"), ("1.5倍", "一點五倍"),
        ):  # fmt: skip
            with self.subTest(digits):
                self.assertEqual(heard(text.of_text(digits)), heard(text.of_text(characters)))

    def test_letters(self):
        self.assertIn("t i 1, s eot 1", heard(text.of_text("呢件T恤"))[0])

    def test_words_for_the_markers(self):
        speech = text.of_text("唔該！我有12個朋友。")
        words = [(word.text, word.places) for word in speech.words]
        self.assertEqual(words[0], ("唔該", [0, 1]))
        self.assertEqual("".join(word for word, _ in words), "唔該我有十二個朋友")
        self.assertEqual(words[-1], ("朋友", [5, 6]))
        self.assertIn([None, None], [places for _, places in words])


class Sounds(unittest.TestCase):
    def test_every_reading_of_the_word_list(self):
        missing = set()

        def look(node, word):
            if node.v:
                first = node.v[0]
                for reading in [first] if len(word) == 1 else first:
                    if not CantoneseSounds.of(reading.jyutping):
                        missing.add((word, reading.jyutping))
            for char, longer in node.items():
                look(longer, word + char)

        look(CANTONESE.annotator._word_list, "")
        self.assertEqual({word for word, _ in missing}, set())

    def test_spelling(self):
        for jyutping, expected in (
            ("gwong2", "gw ong 2"), ("m4", "m 4"), ("ng5", "ng 5"), ("ngo5", "ng o 5"),
            ("aa3", "aa 3"), ("jyut6", "j yut 6"), ("kei4", "k ei 4"), ("la1", "l aa 1"),
            ("pet6", "p e t 6"), ("saa1 aa6", "s aa aa 1 6"),
        ):  # fmt: skip
            with self.subTest(jyutping):
                self.assertEqual(written(CantoneseSounds.of(jyutping)), expected)

    def test_nothing_for_other_signs(self):
        for sign in ("?", "“", "·", "hai", "hai7", "ß", ""):
            self.assertIsNone(CantoneseSounds.of(sign))
