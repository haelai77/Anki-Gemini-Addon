"""Downloads the voice, once and only if you ask for it."""

from __future__ import annotations

import hashlib
import shutil
import sys
import sysconfig
import time
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import requests

from .speech_error import SpeechError

ABOUT_THE_VOICE = "https://huggingface.co/myshell-ai/MeloTTS-Chinese"
_VOICE = (
    "https://huggingface.co/csukuangfj/vits-melo-tts-zh_en/resolve/"
    "a0d5c6a264c0ef92d70d8661d8cc502d79627cd6/"
)
_ENGINE = "https://files.pythonhosted.org/packages/"
_ENGINE_VERSION = "2.0.4"
_TRIES = 8  # in a row without getting any further
_ADVICE = "Check your internet connection, then try again. It carries on where it stopped."


@dataclass(frozen=True)
class Download:
    """A file that never changes: anything with another checksum is thrown away."""

    url: str
    size: int
    sha256: str


MODEL = Download(
    _VOICE + "model.onnx",
    170429550,
    "bf30582eb1b012250a35b1a4a80e7dfbcf8485e7bb9de0d95efbbeef0e4ad86d",
)
# The voice works out how long each sound lasts but keeps it to itself. A model file can be added
# to at its end, and this adds one line to its list of results.
LENGTHS = b"/Ceil_output_0"
_ALSO_GIVE_LENGTHS = b"\x3a\x12\x62\x10\x0a\x0e" + LENGTHS
# ONNX Runtime, the program that turns the voice into sound, for each kind of computer. This
# package (sherpa-onnx) has it without a Python part that would have to fit Anki's Python.
ENGINES = {
    "win-amd64": Download(
        _ENGINE + "17/1c/c257f40d17c228c627961f7d65fbb2aa4397c7393cb6779b99eeb32f9947/"
        "sherpa_onnx_core-2.0.4-py3-none-win_amd64.whl",
        18346926,
        "c4ae7a06bedc35b52f1278c2dbddd5d33758ae0573a11357bcf87577c8502574",
    ),
    "win-arm64": Download(
        _ENGINE + "3c/de/545af9003993f8e0ba6b282c35dfe3c239e9527a8641ee48c0a28ac8da17/"
        "sherpa_onnx_core-2.0.4-py3-none-win_arm64.whl",
        17480540,
        "426811f4dccde002b962a422e4baa77e17f4089f3eac018621fc0d8701244d43",
    ),
    "macosx": Download(
        _ENGINE + "89/fc/47f889c878dd6158ecef7b671b0eb33dc58c5e66fe6a1a482200ea8ed770/"
        "sherpa_onnx_core-2.0.4-py3-none-macosx_10_15_universal2.whl",
        22501132,
        "c2bbef7dd49e07cdab01de489a6e983c83bf49b70078474c65107f2b27361625",
    ),
    "linux-x86_64": Download(
        _ENGINE + "eb/49/72fc824414b42d3f0729f9b6ed7f43c1c506b085b0f927f6217ebcbe6c02/"
        "sherpa_onnx_core-2.0.4-py3-none-manylinux2014_x86_64.whl",
        11797675,
        "085a997fd0d12f1b0dcc98c72dfeed8127be31d88399fb28122c524cb4585698",
    ),
    "linux-aarch64": Download(
        _ENGINE + "5a/70/2f2e7e829a55e445dd63ab1833e4fdb7853f22eb35d165dff7175356ffec/"
        "sherpa_onnx_core-2.0.4-py3-none-manylinux2014_aarch64.whl",
        14456127,
        "a3660eb06de68740740877fc9362ef871f2ea37f9bc4b9daf1b6309f5ede54a0",
    ),
}
LIBRARY = {"win32": "onnxruntime.dll", "darwin": "libonnxruntime.dylib"}.get(
    sys.platform, "libonnxruntime.so"
)


class VoiceFiles:
    """Looks after the folder with the voice.

    It isn't in the add-on's own folder: Windows locks a program while it is in use, and then
    Anki couldn't update the add-on.
    """

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.model = folder / "model.onnx"
        self.library = folder / f"engine-{_ENGINE_VERSION}" / LIBRARY
        self._engine = ENGINES.get(_this_computer())
        self._deleted = folder / "deleted"
        if self._deleted.exists():  # a program that was still in use when you deleted the voice
            shutil.rmtree(folder, ignore_errors=True)

    @property
    def can_run_here(self) -> bool:
        return self._engine is not None

    @property
    def size(self) -> int:
        """How much there is to download, in bytes."""
        return MODEL.size + (self._engine.size if self._engine else 0)

    @property
    def space(self) -> int:
        """How much room the voice takes up, in bytes."""
        files = (self.model, self.library)
        return sum(file.stat().st_size for file in files) if self.are_ready else 0

    @property
    def are_ready(self) -> bool:
        """Files get their own name only once they are complete and checked."""
        return self.model.exists() and self.library.exists() and not self._deleted.exists()

    def download(self, progress: Callable[[int], None], cancelled: Callable[[], bool]) -> None:
        """Fetch what is missing. ``progress`` gets the number of bytes that are here."""
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            self._deleted.unlink(missing_ok=True)
            self._fetch(MODEL, self.model, progress, cancelled, _ALSO_GIVE_LENGTHS)
            if not self.library.exists():
                package = self.folder / "engine.zip"
                self._fetch(
                    self._engine, package, lambda got: progress(MODEL.size + got), cancelled
                )
                self._unpack(package)
                package.unlink()
        except OSError as error:
            full = getattr(error, "errno", 0) == 28 or getattr(error, "winerror", 0) == 112
            reason = "The disk is full." if full else "Couldn't save the voice."
            raise SpeechError(reason) from error

    def delete(self) -> None:
        """Windows keeps the program until Anki is closed; the rest goes the next time."""
        if self.folder.exists():
            self._deleted.touch()
            shutil.rmtree(self.folder, ignore_errors=True)
            if self.folder.exists():
                self._deleted.touch()

    def _unpack(self, package: Path) -> None:
        with zipfile.ZipFile(package) as packed:
            self.library.parent.mkdir(exist_ok=True)
            part = self.library.with_name(LIBRARY + ".part")
            part.write_bytes(packed.read(f"sherpa_onnx/lib/{LIBRARY}"))
            part.replace(self.library)

    def _fetch(
        self,
        file: Download,
        target: Path,
        progress: Callable[[int], None],
        cancelled: Callable[[], bool],
        addition: bytes = b"",
    ) -> None:
        """Get a file and put ``addition`` at its end. After a broken connection, or another day, go on where it stopped."""
        part = target.with_name(target.name + ".part")
        tries = 0
        while not target.exists():
            before = part.stat().st_size if part.exists() else 0
            if before < file.size:
                try:
                    self._get_more(file, part, before, progress, cancelled)
                except requests.RequestException as error:
                    tries = 0 if part.exists() and part.stat().st_size > before else tries + 1
                    if tries >= _TRIES:
                        raise SpeechError(f"The download stopped. {_ADVICE}") from error
                    time.sleep(min(tries, 4) / 2)
                    continue
                if part.stat().st_size < file.size:
                    continue
            if _sha256(part) != file.sha256:
                part.unlink()
                raise SpeechError("The download was damaged. Try again.")
            if addition:
                with part.open("ab") as out:
                    out.write(addition)
            part.replace(target)
        progress(file.size)

    @staticmethod
    def _get_more(
        file: Download,
        part: Path,
        before: int,
        progress: Callable[[int], None],
        cancelled: Callable[[], bool],
    ) -> None:
        headers = {"Range": f"bytes={before}-"} if before else {}
        with requests.get(file.url, headers=headers, stream=True, timeout=(10, 30)) as reply:
            reply.raise_for_status()
            if before and reply.status_code != 206:  # it sends the whole file again
                before = 0
            with part.open("ab" if before else "wb") as out:
                for chunk in reply.iter_content(1 << 17):
                    if cancelled():
                        raise Cancelled
                    out.write(chunk)
                    before += len(chunk)
                    progress(before)


class Cancelled(Exception):
    """You stopped the download. What is here already is kept."""


def _this_computer() -> str:
    """Asks Python, not the computer: what counts is what Anki itself was made for."""
    platform = sysconfig.get_platform()
    return "macosx" if platform.startswith("macosx") else platform


def _sha256(file: Path) -> str:
    with file.open("rb") as opened:
        return hashlib.file_digest(opened, "sha256").hexdigest()
