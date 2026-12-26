import unittest
from unittest import mock

from gemini_chinese_tutor.gemini.gemini_client import GeminiClient
from gemini_chinese_tutor.gemini.tutor import Tutor


class Readings(unittest.TestCase):
    def test_only_usable_choices_are_kept(self):
        def row(phrase, char, pinyin):
            return {"phrase": phrase, "character": char, "means": "x", "pinyin": pinyin}

        found = [row("伞落在", "落", "Là"), row("", "", "là"), row("书", "书", ""), "odd"]
        self.assertEqual(Tutor._usable_readings(found, "把伞落在车上"), [["伞落在", "落", "là"]])
        self.assertEqual(Tutor._usable_readings(None, "你好"), [])

    def test_a_badly_copied_phrase_is_put_right_if_only_one_can_be_meant(self):
        wrong = [{"phrase": "雨伞落", "character": "落", "pinyin": "là"}]
        self.assertEqual(Tutor._usable_readings(wrong, "把伞落在车上")[0][0], "把伞落在车")
        self.assertEqual(Tutor._usable_readings(wrong, "落下，落在车上")[0][0], "雨伞落")


class Cantonese(unittest.TestCase):
    def ask(self, **options):
        sent = {}

        def call(model, system, prompt, schema):
            sent.update(prompt=prompt, schema=schema)
            return {"english": "Hi.", "chinese": "你好。", "cantonese": "你好呀。"}

        client = GeminiClient("key", ["model"])
        with mock.patch.object(client, "_call", side_effect=call):
            found = Tutor(client).write_passage("好", "", [], "known", 1, **options)
        return found, sent

    def test_only_when_wanted(self):
        _, sent = self.ask()
        self.assertNotIn("cantonese", sent["schema"]["properties"])
        self.assertNotIn("Cantonese", sent["prompt"])

    def test_an_answer_in_it_brings_a_model_answer_if_there_is_none(self):
        client = mock.Mock()
        client.ask.return_value = ({"verdict": "correct"}, "m")
        for model_answer in ("", "你好呀。"):
            Tutor(client).check_cantonese("Hi.", "你好。", model_answer, "你好。")
            system, prompt, schema = client.ask.call_args.args
            self.assertIn("Cantonese tutor", system)
            self.assertEqual("cantonese" in schema["properties"], not model_answer)

    def test_comes_with_the_text(self):
        found, sent = self.ask(cantonese=True)
        self.assertEqual(found["cantonese"], "你好呀。")
        self.assertIn("cantonese", sent["schema"]["required"])
