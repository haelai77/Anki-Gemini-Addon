import hashlib
import io
import tempfile
import threading
import unittest
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

from gemini_chinese_tutor.speech import voice_files
from gemini_chinese_tutor.speech.speech_error import SpeechError
from gemini_chinese_tutor.speech.voice_files import LIBRARY, Cancelled, Download, VoiceFiles


def _package():
    file = io.BytesIO()
    with zipfile.ZipFile(file, "w") as packed:
        packed.writestr(f"sherpa_onnx/lib/{LIBRARY}", "program")
        packed.writestr("sherpa_onnx/lib/other.txt", "not needed")
    return file.getvalue()


CONTENTS = {"/model": bytes(range(256)) * 4000, "/engine": _package()}


class Server(BaseHTTPRequestHandler):
    """Sends at most ``most`` bytes at a time and then hangs up, like a bad connection."""

    most = 1 << 30
    asked = []

    def do_GET(self):
        data = CONTENTS[self.path]
        wanted = self.headers.get("Range")
        self.asked.append((self.path, wanted))
        start = int(wanted[6:-1]) if wanted else 0
        self.send_response(206 if wanted else 200)
        self.send_header("Content-Length", str(len(data) - start))
        self.end_headers()
        self.wfile.write(data[start : start + self.most])

    def log_message(self, *_):
        pass


class Downloading(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name) / "voice"
        server = ThreadingHTTPServer(("127.0.0.1", 0), Server)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        files = {
            path: Download(
                f"http://127.0.0.1:{server.server_port}{path}",
                len(data),
                hashlib.sha256(data).hexdigest(),
            )
            for path, data in CONTENTS.items()
        }
        for name, value in (
            ("MODEL", files["/model"]),
            ("ENGINES", {voice_files._this_computer(): files["/engine"]}),
        ):
            patch = mock.patch.object(voice_files, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        sleep = mock.patch.object(voice_files.time, "sleep")
        sleep.start()
        self.addCleanup(sleep.stop)
        Server.most, Server.asked = 1 << 30, []
        self.files = VoiceFiles(self.folder)
        self.seen = []

    def download(self, cancelled=lambda: False):
        self.files.download(self.seen.append, cancelled)

    def test_everything_arrives(self):
        self.assertFalse(self.files.are_ready)
        self.download()
        self.assertTrue(self.files.are_ready)
        added = self.files.model.read_bytes().removeprefix(CONTENTS["/model"])
        self.assertEqual(added, voice_files._ALSO_GIVE_LENGTHS)
        self.assertEqual(self.files.library.read_text(), "program")
        self.assertEqual(self.seen[-1], self.files.size)
        self.assertEqual(self.seen, sorted(self.seen))
        kept = {file.name for file in self.folder.rglob("*") if file.is_file()}
        self.assertEqual(kept, {"model.onnx", LIBRARY})

    def test_goes_on_after_the_connection_breaks(self):
        Server.most = 300_000
        self.download()
        self.assertTrue(self.files.are_ready)
        self.assertGreater(sum(path == "/model" for path, _ in Server.asked), 3)

    def test_cancel_and_go_on_later(self):
        with self.assertRaises(Cancelled):
            self.download(cancelled=lambda: bool(self.seen) and self.seen[-1] > 400_000)
        self.assertFalse(self.files.are_ready)
        Server.asked = []
        self.files = VoiceFiles(self.folder)
        self.download()
        self.assertTrue(self.files.are_ready)
        self.assertTrue(Server.asked[0][1])  # it asked for the rest only

    def test_a_damaged_file_is_not_used(self):
        damaged = {**CONTENTS, "/model": b"x" * len(CONTENTS["/model"])}
        with mock.patch.dict(CONTENTS, damaged), self.assertRaises(SpeechError):
            self.download()
        self.assertFalse(self.files.are_ready)
        self.download()
        self.assertTrue(self.files.are_ready)

    def test_no_connection(self):
        Server.most = 0
        with self.assertRaises(SpeechError) as caught:
            self.download()
        self.assertIn("internet connection", str(caught.exception))

    def test_delete(self):
        self.download()
        self.files.delete()
        self.assertFalse(self.folder.exists())

    def test_delete_while_windows_keeps_the_program(self):
        self.download()
        with mock.patch.object(voice_files.shutil, "rmtree"):
            self.files.delete()
        self.assertFalse(self.files.are_ready)
        VoiceFiles(self.folder)  # the next time Anki starts
        self.assertFalse(self.folder.exists())

    def test_unknown_computer(self):
        with mock.patch.object(voice_files.sysconfig, "get_platform", return_value="plan9"):
            self.assertFalse(VoiceFiles(self.folder).can_run_here)
