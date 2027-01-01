import re
import unittest

from gemini_chinese_tutor.practice.hints import MOST_WORDS, Hints
from tests.dictionaries import CANTONESE, MANDARIN

DINNER = "今天我想请你来我家吃晚饭。请六点来。我们一起吃好吃的中国菜。"


def plain(html):
    return re.sub(r"<rt>.*?</rt>|<[^>]+>", "", html)


def mandarin(answer):
    return Hints(answer, MANDARIN.annotator.word_spans(answer), MANDARIN.annotator.annotate(answer))


def cantonese(answer, simplified=False):
    syllables = CANTONESE.annotator.annotate(answer, simplified)
    return Hints(answer, CANTONESE.lookup.word_spans(answer), syllables)


def hints(answer, word="", new=()):
    return [
        [plain(html) for html in step["html"]] for step in mandarin(answer).steps(word, new)
    ]


class Words(unittest.TestCase):
    def test_leaves_out_short_known_words_and_the_word_on_the_card(self):
        words = hints(DINNER, "晚饭")[0]
        self.assertIn("今天", words)
        self.assertNotIn("晚饭", words)
        self.assertNotIn("我", words)
        self.assertNotIn("我们", words)

    def test_a_short_word_counts_if_it_is_new(self):
        self.assertIn("请", hints(DINNER, "晚饭", [(4, 5)])[0])

    def test_new_words_come_before_others_when_there_are_many(self):
        answer = "今天明天昨天，学生老师朋友，苹果水果，医院。"
        words = hints(answer, "", [(20, 22)])[0]
        self.assertEqual(len(words), MOST_WORDS)
        self.assertEqual(words[-1], answer[20:22])

    def test_each_word_once(self):
        words = hints("我喜欢苹果，他也喜欢苹果。")[0]
        self.assertEqual(len(words), len(set(words)))

    def test_has_pinyin(self):
        html = mandarin("我喜欢苹果。").steps("")[0]["html"]
        self.assertIn("<rt>huān</rt>", "".join(html).replace("huan", "huān"))


class Beginnings(unittest.TestCase):
    def test_the_first_words_of_every_sentence(self):
        starts = hints(DINNER)[1]
        self.assertEqual(len(starts), 3)
        for start, sentence in zip(starts, DINNER.split("。")):
            self.assertTrue(sentence.startswith(start) and 0 < len(start) < len(sentence), start)

    def test_little_of_a_short_sentence(self):
        self.assertEqual(hints(DINNER)[1][1], "请")

    def test_no_closing_quote_from_the_sentence_before(self):
        self.assertEqual(hints("他说：“我明天去北京。”你喜欢吗？")[-1][1], "你")

    def test_a_sentence_of_one_word_is_not_given_away(self):
        self.assertEqual(hints("好。", "好"), [])


class InCantonese(unittest.TestCase):
    ANSWER = "今日我想請你嚟我屋企食晚飯。佢哋六點嚟。"

    def test_words_and_beginnings(self):
        words, starts = [
            [plain(html) for html in step["html"]] for step in cantonese(self.ANSWER).steps("晚飯")
        ]
        self.assertIn("屋企", words)
        for left_out in ("晚飯", "佢哋"):  # on the card, and too plain
            self.assertNotIn(left_out, words)
        self.assertEqual(starts, ["今日我想", "佢哋"])

    def test_has_jyutping_and_your_characters(self):
        html = "".join(cantonese(self.ANSWER, simplified=True).steps("")[0]["html"])
        self.assertIn("<rt>faan6</rt>", html)
        self.assertIn("饭", html)


if __name__ == "__main__":
    unittest.main()
