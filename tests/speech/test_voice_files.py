import hashlib
import io
import tempfile
import threading
import unittest
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from dataclasses import replace
from pathlib import Path
from unittest import mock

from gemini_chinese_tutor.speech import voice_files
from gemini_chinese_tutor.speech.speech_error import SpeechError
from gemini_chinese_tutor.speech.voice import Download
from gemini_chinese_tutor.speech.voice_files import LIBRARY, Cancelled, VoiceFiles
from gemini_chinese_tutor.speech.voices import CANTONESE, MANDARIN


def _package():
    file = io.BytesIO()
    with zipfile.ZipFile(file, "w") as packed:
        packed.writestr(f"sherpa_onnx/lib/{LIBRARY}", "program")
        packed.writestr("sherpa_onnx/lib/other.txt", "not needed")
    return file.getvalue()


CONTENTS = {
    "/model": bytes(range(256)) * 4000,
    "/other": b"Cantonese" * 1000,
    "/engine": _package(),
}


class Server(BaseHTTPRequestHandler):
    """Sends at most ``most`` bytes at a time and then hangs up, like a bad connection."""

    most = 1 << 30
    asked = []

    def do_GET(self):
        wanted = self.headers.get("Range")
        self.asked.append((self.path, wanted))
        data = CONTENTS.get(self.path.split("?")[0])
        if data is None:
            self.send_error(404)
            return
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
        engines = {voice_files._this_computer(): files["/engine"]}
        patch = mock.patch.object(voice_files, "ENGINES", engines)
        patch.start()
        self.addCleanup(patch.stop)
        self.voice = replace(MANDARIN, model=files["/model"])
        sleep = mock.patch.object(voice_files.time, "sleep")
        sleep.start()
        self.addCleanup(sleep.stop)
        Server.most, Server.asked = 1 << 30, []
        self.files = VoiceFiles(self.folder, self.voice)
        self.other = VoiceFiles(self.folder, replace(CANTONESE, model=files["/other"]))
        self.seen = []

    def download(self, cancelled=lambda: False):
        self.files.download(self.seen.append, cancelled)

    def test_everything_arrives(self):
        self.assertFalse(self.files.are_ready)
        size = self.files.size
        self.download()
        self.assertTrue(self.files.are_ready)
        added = self.files.model.read_bytes().removeprefix(CONTENTS["/model"])
        self.assertEqual(added, MANDARIN.addition)
        self.assertEqual(self.files.library.read_text(), "program")
        self.assertEqual(self.seen[-1], size)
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
        self.files = VoiceFiles(self.folder, self.voice)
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

    def test_uses_the_copy_if_the_file_is_gone(self):
        gone = replace(self.voice.model, url=self.voice.model.url + "-gone", copy=self.voice.model.url)
        self.files = VoiceFiles(self.folder, replace(self.voice, model=gone))
        self.download()
        self.assertTrue(self.files.are_ready)
        asked = [path for path, _ in Server.asked if path != "/engine"]
        self.assertEqual(asked, ["/model-gone", "/model"])

    def test_the_copy_goes_on_where_the_other_stopped(self):
        copy = replace(self.voice.model, copy=self.voice.model.url + "?copy")
        self.files = VoiceFiles(self.folder, replace(self.voice, model=copy))
        Server.most = 600_000
        self.download()
        self.assertTrue(self.files.are_ready)
        (first, whole), (second, rest) = Server.asked[:2]
        self.assertEqual([first, second], ["/model", "/model?copy"])
        self.assertIsNone(whole)
        self.assertTrue(rest)

    def test_uses_the_copy_if_the_file_is_replaced(self):
        address = self.voice.model.url
        for wrong in (b"<html>Moved</html>", b"x" * len(CONTENTS["/model"])):
            moved = replace(self.voice.model, url=address + "-moved", copy=address)
            files = VoiceFiles(self.folder / str(len(wrong)), replace(self.voice, model=moved))
            with mock.patch.dict(CONTENTS, {"/model-moved": wrong}):
                files.download(self.seen.append, lambda: False)
            self.assertTrue(files.are_ready)

    def test_gives_up_on_a_page_that_is_not_the_file(self):
        with mock.patch.dict(CONTENTS, {"/model": b"<html>Moved</html>"}):
            with self.assertRaises(SpeechError):
                self.download()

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
        VoiceFiles(self.folder, self.voice)  # the next time Anki starts
        self.assertFalse(self.folder.exists())

    def test_the_second_voice_uses_the_same_engine(self):
        both = self.other.size
        self.download()
        self.assertEqual(self.other.size, both - len(CONTENTS["/engine"]))
        Server.asked = []
        self.other.download(self.seen.append, lambda: False)
        self.assertEqual([path for path, _ in Server.asked], ["/other"])
        self.assertTrue(self.files.are_ready and self.other.are_ready)
        self.assertEqual(self.other.model.read_bytes(), CONTENTS["/other"])

    def test_deleting_one_voice_leaves_the_other(self):
        self.download()
        self.other.download(self.seen.append, lambda: False)
        space = self.files.space
        self.files.delete()
        self.assertFalse(self.files.are_ready)
        self.assertTrue(self.other.are_ready)
        self.assertEqual(space, len(CONTENTS["/model"]) + len(MANDARIN.addition))
        self.assertEqual(self.other.space, len(CONTENTS["/other"]) + len("program"))
        self.other.delete()
        self.assertFalse(self.folder.exists())

    def test_deleting_while_the_other_is_being_downloaded(self):
        self.download()
        with self.assertRaises(Cancelled):  # it has begun
            self.other.download(self.seen.append, lambda: True)
        (self.folder / "cantonese.onnx.part").write_bytes(b"Canto")
        self.files.delete()
        Server.asked = []
        self.other.download(self.seen.append, lambda: False)
        self.assertEqual(Server.asked, [("/other", "bytes=5-")])
        self.assertTrue(self.other.are_ready)

    def test_unknown_computer(self):
        with mock.patch.object(voice_files.sysconfig, "get_platform", return_value="plan9"):
            self.assertFalse(VoiceFiles(self.folder, self.voice).can_run_here)
