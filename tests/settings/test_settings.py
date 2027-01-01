import sys
import unittest
from unittest import mock

with mock.patch.dict(sys.modules, {"aqt": mock.MagicMock()}):
    from gemini_chinese_tutor.settings.settings import LANGUAGES, Settings


class Kept(Settings):
    """Keeps the settings here instead of in Anki."""

    def __init__(self, **config):
        self.config = config

    def get(self, name):
        return self.config.get(name)

    def put(self, name, value):
        self.config[name] = value


class Practising(unittest.TestCase):
    def test_each_choice_is_kept(self):
        settings = Kept(cantonese="off")
        for language in (*LANGUAGES, *reversed(LANGUAGES)):
            settings.practise(language)
            self.assertEqual(settings.practising, language)
            self.assertEqual(settings.cantonese_on, language != "mandarin")
            self.assertEqual(settings.cantonese_first, language == "cantonese")

    def test_settings_from_before_there_was_a_choice(self):
        self.assertEqual(Kept(cantonese="off").practising, "mandarin")
        self.assertEqual(Kept(cantonese="simplified").practising, "both")

    def test_your_characters_stay(self):
        settings = Kept(cantonese="simplified")
        settings.practise("cantonese")
        self.assertTrue(settings.cantonese_simplified)


if __name__ == "__main__":
    unittest.main()
