import tempfile
import unittest
from pathlib import Path
from unittest import mock

import gemini_chinese_tutor
from gemini_chinese_tutor.practice.passage_store import PASSAGES_FILE, PassageStore


class Saved(unittest.TestCase):
    def test_kept_between_sessions(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "user_files" / "p.json"
            for i in range(7):
                PassageStore(file).add(1, {"english": str(i), "chinese": "好"})
            kept = [p["english"] for p in PassageStore(file).all_for(1)]
        self.assertEqual(kept, ["2", "3", "4", "5", "6"])

    def test_a_locked_file_does_not_lose_the_text(self):
        with tempfile.TemporaryDirectory() as folder:
            passages = PassageStore(Path(folder) / "user_files" / "p.json")
            with mock.patch.object(Path, "replace", side_effect=PermissionError):
                passages.add(1, {"english": "a", "chinese": "好"})
            self.assertEqual(len(passages.all_for(1)), 1)
            passages.add(1, {"english": "b", "chinese": "好"})
            self.assertEqual(len(PassageStore(passages.file).all_for(1)), 2)

    def test_the_file_is_where_anki_keeps_it_on_an_update(self):
        package = Path(gemini_chinese_tutor.__file__).parent
        self.assertEqual(PASSAGES_FILE, package / "user_files" / "passages.json")
