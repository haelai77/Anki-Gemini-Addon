import os
import tempfile
import unittest
from pathlib import Path

from gemini_chinese_tutor.speech.saved_recordings import SavedRecordings

ABOUT = {"times": [0.05, 0.2], "shape": [[1, 2], [3, 4]]}


class SavedSound(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name) / "audio"
        self.saved = SavedRecordings(self.folder)

    def test_it_comes_back_the_same_even_after_a_restart(self):
        wav = b"RIFF\n\x00\n sound"  # with line ends in the sound
        self.assertIsNone(self.saved.load(("a",)))
        self.saved.save(("a",), wav, ABOUT)
        self.assertEqual(SavedRecordings(self.folder).load(("a",)), (wav, ABOUT))
        self.assertIsNone(self.saved.load(("b",)))

    def test_size_and_clear(self):
        self.assertEqual(self.saved.size, 0)
        self.saved.save("a", bytes(1000), ABOUT)
        self.saved.save("a", bytes(1000), ABOUT)  # the same one again
        self.assertEqual(self.saved.size, self._on_disk())
        self.assertEqual(SavedRecordings(self.folder).size, self._on_disk())
        self.saved.clear()
        self.assertEqual((self.saved.size, self.folder.exists()), (0, False))
        self.saved.save("b", bytes(10), ABOUT)
        self.assertTrue(self.saved.load("b"))

    def test_the_longest_unused_go_first(self):
        saved = SavedRecordings(self.folder, limit=5000)
        for number in range(4):
            saved.save(number, bytes(1000), ABOUT)
            os.utime(saved._file(number), (number, number))
        saved.load(0)  # used again
        saved.save(4, bytes(1000), ABOUT)
        kept = [number for number in range(5) if saved.load(number)]
        self.assertEqual(kept, [0, 2, 3, 4])
        self.assertEqual(saved.size, self._on_disk())
        self.assertLessEqual(saved.size, 5000)

    def test_a_damaged_file_is_made_again(self):
        self.saved.save("a", b"sound", ABOUT)
        self.saved._file("a").write_bytes(b"nonsense")
        self.assertIsNone(self.saved.load("a"))
        self.saved.save("a", b"sound", ABOUT)
        self.assertEqual(self.saved.load("a"), (b"sound", ABOUT))

    def test_a_folder_that_cannot_be_made(self):
        self.folder.write_text("a file in its place")
        self.saved.save("a", b"sound", ABOUT)
        self.assertIsNone(self.saved.load("a"))

    def _on_disk(self):
        return sum(file.stat().st_size for file in self.folder.iterdir())


if __name__ == "__main__":
    unittest.main()
