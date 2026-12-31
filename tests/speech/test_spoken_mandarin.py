import unittest

from gemini_chinese_tutor.mandarin.pinyin_spelling import PinyinSpelling
from gemini_chinese_tutor.speech.melo_sounds import MeloSounds
from gemini_chinese_tutor.speech.spoken_mandarin import SpokenMandarin
from tests.dictionaries import MANDARIN

text = SpokenMandarin(MANDARIN)


def written(sound):
    return " ".join([*sound.names, *map(str, dict.fromkeys(sound.tones))])


def heard(speech):
    """What the voice says, a string for each sentence."""
    return [", ".join(map(written, sentence.sounds)) for sentence in speech.sentences]


class OfText(unittest.TestCase):
    def test_says_the_reading_that_is_shown(self):
        self.assertEqual(
            heard(text.of_text("我还没还你的书。")),
            ["w o 3, h ai 2, m ei 2, h uan 2, n i 3, d e 5, sh u 1, . 0"],
        )

    def test_uses_the_readings_gemini_chose(self):
        line = "她在家看孩子。"
        self.assertIn("k an 4", heard(text.of_text(line))[0])
        self.assertIn("k an 1", heard(text.of_text(line, [["看孩子", "看", "kān"]]))[0])

    def test_one_sentence_at_a_time(self):
        found = heard(text.of_text("你好！“你去哪儿？”他问。我去学校\n再见……"))
        self.assertEqual([sentence[-3] for sentence in found], ["!", "?", ".", ".", "."])
        self.assertEqual(heard(text.of_text("……。")), [])

    def test_pauses(self):
        found = heard(text.of_text("苹果、香蕉，，都有；好。"))[0]
        self.assertEqual((found.count(", 0"), found.count(". 0")), (3, 1))

    def test_numbers_and_letters(self):
        self.assertEqual(heard(text.of_text("下午3点")), heard(text.of_text("下午三点")))
        self.assertIn("t iy 7 9", heard(text.of_text("这件T恤"))[0])

    def test_words_for_the_markers(self):
        speech = text.of_text("你好！我有12本书，很好看。")
        words = [(word.text, word.places) for word in speech.words]
        self.assertEqual("".join(word for word, _ in words), "你好我有十二本书很好看")
        self.assertEqual(words[0], ("你好", [0, 1]))
        # The panel draws no pinyin over 12, so there is nothing to highlight.
        number = next(word for word in words if word[0].startswith("十二"))
        self.assertEqual(number[1][:2], [None, None])
        self.assertEqual(words[-1][1][-1], 8)
        count = sum(len(sentence.characters) for sentence in speech.sentences)
        self.assertEqual(count, len("你好我有十二本书很好看"))
        self.assertEqual(speech.sentences[1].characters[:2], [0, 1])


    def test_words_are_those_of_the_dictionary(self):
        words = [word.text for word in text.of_text("他长得很高，你得跑得快一点。").words]
        self.assertEqual(words[:5], ["他", "长", "得", "很", "高"])
        self.assertEqual(words[-1], "一点")
        self.assertNotIn("跑得快", words)

    def test_tones_as_they_are_said(self):
        self.assertEqual(heard(text.of_text("雨伞")), ["y v 2, s an 3, . 0"])


class Sounds(unittest.TestCase):
    def test_every_syllable_of_the_dictionary(self):
        missing = {
            syllable
            for word, entries in MANDARIN.cedict.entries.items()
            for pinyin, _ in entries
            if len(pinyin.split()) == len(word)
            for char, syllable in zip(word, pinyin.lower().split())
            # Not 瓩, which is qiān wǎ in one character, or characters nobody can read.
            if "\u4e00" <= char <= "\u9fff" and syllable.isalpha() and syllable != "xx"
            if not MeloSounds.of(PinyinSpelling.numbered(syllable))
        }
        self.assertEqual(missing, set())

    def test_spelling(self):
        for sound, expected in (
            ("shi4", "sh ir 4"), ("zi5", "z i0 5"), ("xue2", "x ve 2"), ("yuan2", "y van 2"),
            ("nü3", "n v 3"), ("an1", "AA an 1"), ("yan2", "y En 2"), ("shei2", "sh ei 2"),
            ("ju4", "j v 4"), ("you3", "y ou 3"), ("er2", "EE er 2"),
        ):  # fmt: skip
            with self.subTest(sound):
                self.assertEqual(written(MeloSounds.of(sound)), expected)

    def test_nothing_for_other_signs(self):
        for char in "“”·ß":
            self.assertIsNone(MeloSounds.of(char))
