import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from gemini_chinese_tutor.fields import choose, guess, options, word_in

WORDS = [
    ("学习", "學習", "xué xí", "to study", "个", "我在学校学习。", "I study at school."),
    ("朋友", "朋友", "péng you", "friend", "个", "他是我的朋友。", "He is my friend."),
    ("书", "書", "shū", "book", "本", "这本书很好看。", "This book is good."),
    ("老师", "老師", "lǎo shī", "teacher", "个", "老师来了。", "The teacher is here."),
    ("喜欢", "喜歡", "xǐ huan", "to like", "", "我喜欢喝茶。", "I like drinking tea."),
    ("苹果", "蘋果", "píng guǒ", "apple", "个", "我想买苹果。", "I want to buy apples."),
    ("医院", "醫院", "yī yuàn", "hospital", "个", "医院在哪里？", "Where is the hospital?"),
    ("漂亮", "漂亮", "piào liang", "pretty", "", "她很漂亮。", "She is pretty."),
]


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

    def test_choosing_a_word_does_not_let_in_japanese_cards(self):
        notes, japanese = [[w[0], w[3]] for w in WORDS], ["電車", "でんしゃ"]
        chosen = choose(guess(("Front", "Back"), notes), "Front", None)
        self.assertEqual(chosen.read(japanese), ("", ""))
        self.assertTrue(chosen.is_other_language(japanese))
        self.assertFalse(chosen.is_other_language(notes[0]))
        self.assertEqual(choose(guess(("Front", "Back"), notes), "Front", None, True).read(japanese)[0], "電車")

    def test_chinese_explained_in_japanese_or_korean(self):
        for meanings in (["勉強する", "友だち", "ほん"], ["공부하다", "친구", "책"]):
            notes = [[w[0], w[2], m] for w, m in zip(WORDS, meanings)]
            found = guess(("Front", "Reading", "Back"), notes)
            self.assertEqual([found.read(n) for n in notes], [(n[0], n[2]) for n in notes])

    def test_your_choice_wins(self):
        names, notes = ("Front", "Back", "Extra"), [[w[0], w[3], w[1]] for w in WORDS]
        found = guess(names, notes)
        self.assertEqual(choose(found, "Extra", None).read(notes[0]), ("學習", "to study"))
        self.assertEqual(choose(found, "Front", "").read(notes[0]), ("学习", ""))
        self.assertEqual(choose(found, "Renamed", None), found)

    def test_your_choice_keeps_the_others_as_a_fallback(self):
        notes = [[w[0], w[3]] for w in WORDS[:5]] + [[w[3], w[0]] for w in WORDS[5:]]
        found = choose(guess(("Front", "Back"), notes), "Front", None)
        self.assertEqual([found.read(n)[0] for n in notes], [w[0] for w in WORDS])

    def test_words_to_choose_from(self):
        names = ("Word", "Same", "Pinyin", "Synonym", "Meaning", "Sound", "Example")
        card = ["老师", "老师", "lǎo shī", "教师", "teacher", "[sound:老师.mp3]", "老师来了。<br>The teacher is here."]
        words, meanings = options(guess(names, [card]), card)
        self.assertEqual(
            words, [["Word", "老师", True], ["Synonym", "教师", False], ["Example", "老师来了", False]]
        )
        self.assertEqual(
            meanings, [["Meaning", "teacher", True], ["Example", "The teacher is here", False]]
        )

    def test_what_is_in_use_is_always_among_the_choices(self):
        for card in (
            ["synonym 老师; 教师", "teacher"],
            ["学习", "(v.) to study; to learn (a skill)"],
            ["学习", "to study<br>我在学校学习。"],
            ["学习 - to study", ""],
            ["to study", "学习 xué xí"],
        ):
            with self.subTest(card):
                found = guess(("Front", "Back"), [card])
                words, meanings = options(found, card)
                self.assertEqual([w[1] for w in words if w[2]], [found.read(card)[0]])
                self.assertEqual(len([m for m in meanings if m[2]]), 1)

    def test_no_notes(self):
        self.assertEqual(guess(("Front", "Back"), []).word, ())


class WordInAField(unittest.TestCase):
    def test_extra_text_is_dropped(self):
        for field, word in [
            ("你好 (nǐ hǎo)", "你好"),
            ("你好[ni3 hao3]", "你好"),
            ("你好nǐhǎo", "你好"),
            ("nǐ hǎo 你好", "你好"),
            ("学习 學習", "学习"),
            ("学习／學習", "学习"),
            ("学习 to study, to learn", "学习"),
            ("学习 - to study", "学习"),
            ("(量) 个", "个"),
            ("你好！", "你好"),
            ("卡拉OK", "卡拉OK"),
            ("T恤", "T恤"),
            ("除了…以外", "除了...以外"),
            ("<div>打<b>电话</b></div>[sound:打电话.mp3]", "打电话"),
            ("[sound:你好.mp3]", ""),
            ("the character 气", ""),
            ("", ""),
        ]:
            with self.subTest(field):
                self.assertEqual(word_in(field), word)

    def test_a_field_you_chose_is_read_more_freely(self):
        self.assertEqual(word_in("the character 气", strict=False), "气")
        self.assertEqual(word_in("我在学校学习。<br>to study (学习)", strict=False), "我在学校学习")
        self.assertEqual(word_in("我在学校学习。<br>学习", strict=False), "学习")


if __name__ == "__main__":
    unittest.main()
