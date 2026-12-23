import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parents[1]))
from gemini_chinese_tutor import models as m


class Order(unittest.TestCase):
    def test_recommended_by_default(self):
        self.assertEqual([x.id for x, _ in m.ordered([])], [x.id for x in m.MODELS])

    def test_starts_with_these_ticked(self):
        on = [x.name.removeprefix("Gemini ") for x, on in m.ordered([]) if on]
        self.assertEqual(on, ["3 Flash", "3.1 Flash-Lite", "3.5 Flash-Lite", "Helium"])

    def test_own_order_keeps_new_and_custom_models(self):
        last = m.MODELS[-1].id
        found = m.ordered([[last, True], ["my-model", True], [m.MODELS[0].id, False]])
        self.assertEqual([x.id for x, _ in found[:3]], [last, "my-model", m.MODELS[0].id])
        self.assertFalse(found[2][1])
        self.assertEqual(len(found), len(m.MODELS) + 1)


class Counting(unittest.TestCase):
    def test_saved_and_cleared_each_day(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "user_files" / "usage.json"
            usage = m.Usage(file)
            usage.add("a")
            usage.use_up("b", 30)
            again = m.Usage(file)
            self.assertEqual((again.today("a"), again.used_up("b")), (1, True))
            with mock.patch.object(m, "_pacific", return_value=datetime(2099, 1, 1)):
                self.assertEqual((again.today("a"), again.used_up("b")), (0, False))
            self.assertEqual(again.daily_limit(m.Model("b", "B", 20)), 30)

    def test_damaged_file_is_ignored(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "usage.json"
            file.write_text("{oops", encoding="utf-8")
            self.assertEqual(m.Usage(file).today("a"), 0)

    def test_reset_is_midnight_pacific(self):
        for month, hour in ((12, 8), (7, 7)):
            reset = m.next_reset(datetime(2026, month, 23, 2, tzinfo=timezone.utc))
            self.assertEqual(
                reset.astimezone(timezone.utc), datetime(2026, month, 23, hour, tzinfo=timezone.utc)
            )


if __name__ == "__main__":
    unittest.main()
