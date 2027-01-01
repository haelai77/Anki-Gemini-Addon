import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import requests

from gemini_chinese_tutor.settings.install_count import InstallCount


class InstallCountTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.note = Path(folder.name) / "user_files" / "counted.txt"
        changed = patch.object(InstallCount, "COUNTED", self.note)
        changed.start()
        self.addCleanup(changed.stop)

    def count(self, *answers) -> int:
        """Starts Anki once for each answer. How often GitHub was asked."""
        with patch("requests.get", side_effect=answers) as get:
            for _ in answers:
                InstallCount.count_once()
        return get.call_count

    def test_counts_once(self):
        good = MagicMock(ok=True)
        self.assertEqual(self.count(good, good, good), 1)

    def test_tries_again_until_it_worked(self):
        no, good = MagicMock(ok=False), MagicMock(ok=True)
        self.assertEqual(self.count(requests.ConnectionError(), no, good, good), 3)

    def test_a_folder_it_cannot_write_to_does_no_harm(self):
        self.note.parent.write_text("a file with the folder's name")
        self.assertEqual(self.count(MagicMock(ok=True)), 1)


if __name__ == "__main__":
    unittest.main()
