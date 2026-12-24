import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import gemini_chinese_tutor
from gemini_chinese_tutor.gemini import model_usage
from gemini_chinese_tutor.gemini.gemini_model import GeminiModel
from gemini_chinese_tutor.gemini.model_usage import USAGE_FILE, ModelUsage


class Counting(unittest.TestCase):
    def test_saved_and_cleared_each_day(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "user_files" / "usage.json"
            usage = ModelUsage(file)
            usage.count("a")
            usage.mark_used_up("b", 30)
            again = ModelUsage(file)
            self.assertEqual((again.sent_today("a"), again.is_used_up("b")), (1, True))
            with mock.patch.object(model_usage, "_pacific", return_value=datetime(2099, 1, 1)):
                self.assertEqual((again.sent_today("a"), again.is_used_up("b")), (0, False))
            self.assertEqual(again.daily_limit(GeminiModel("b", "B", 20)), 30)

    def test_damaged_file_is_ignored(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "usage.json"
            file.write_text("{oops", encoding="utf-8")
            self.assertEqual(ModelUsage(file).sent_today("a"), 0)

    def test_reset_is_midnight_pacific(self):
        for month, hour in ((12, 8), (7, 7)):
            reset = ModelUsage.next_reset(datetime(2026, month, 23, 2, tzinfo=timezone.utc))
            self.assertEqual(
                reset.astimezone(timezone.utc), datetime(2026, month, 23, hour, tzinfo=timezone.utc)
            )

    def test_the_file_is_where_anki_keeps_it_on_an_update(self):
        package = Path(gemini_chinese_tutor.__file__).parent
        self.assertEqual(USAGE_FILE, package / "user_files" / "usage.json")
