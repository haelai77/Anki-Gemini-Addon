"""Reads the Chinese in the panel aloud."""

from __future__ import annotations

import base64
import json
import math
import threading
from collections import OrderedDict
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

from aqt import mw

from ..speech.installed_voice import InstalledVoice
from ..speech.saved_recordings import LIMIT, SavedRecordings
from ..speech.speech_error import SpeechError
from ..speech.spoken_cantonese import SpokenCantonese
from ..speech.spoken_mandarin import SpokenMandarin
from ..speech.spoken_text import Sentence, Speech
from ..speech.voice_files import Cancelled
from ..speech.voices import CANTONESE, MANDARIN

if TYPE_CHECKING:
    from .tutor_panel import TutorPanel

SPEEDS = (1, 0.75, 0.5)  # the page plays its recordings at these
KEEP = 60  # recordings in memory, so that hearing one again takes no time
CLOSE_AFTER = 300  # seconds of silence, because a voice needs some 300 MB of memory
# The setting that shows the play buttons for each language.
SETTINGS = {"mandarin": "read_aloud", "cantonese": "read_cantonese_aloud"}


class ReadAloud:
    """Has a voice downloaded when you ask for it, and speaks in the background."""

    def __init__(self, panel: TutorPanel) -> None:
        self._panel = panel
        folder = Path(mw.pm.base) / "gemini_chinese_tutor_voice"
        self._voices = {
            "mandarin": InstalledVoice(MANDARIN, SpokenMandarin(panel.mandarin), folder),
            "cantonese": InstalledVoice(CANTONESE, SpokenCantonese(panel.cantonese), folder),
        }
        self._busy = threading.Lock()  # held by whoever uses a voice
        self._downloading = threading.Lock()  # one at a time, because they share the engine
        self._recordings: OrderedDict[tuple, dict] = OrderedDict()
        self._saved = SavedRecordings(Path(mw.pm.base) / "gemini_chinese_tutor_audio")
        self._keeps_audio = False  # the setting, as it was when the work began
        self._wanted = 0  # the click that is being answered; 0 after you stop it
        self._saying = 0  # the click whose sound is being made
        # What to have ready before you click, and the text, marks and voices that it is for.
        self._ahead: list[tuple[InstalledVoice, Sentence]] = []
        self._ahead_for: tuple | None = None
        self._timer: threading.Timer | None = None

    def to_page(self) -> dict:
        settings = self._panel.settings
        speed, volume = settings.get("read_aloud_speed"), settings.get("read_aloud_volume")
        voices = {
            language: voice.to_page(bool(settings.get(SETTINGS[language])))
            for language, voice in self._voices.items()
        }
        return {
            **voices,
            "speed": speed if speed in SPEEDS else 1,
            "speeds": SPEEDS,
            "volume": volume if volume in range(101) else 100,
            "keep": bool(settings.get("keep_audio")),
            "saved": math.ceil(self._saved.size / 1e6),
            "most": round(LIMIT / 1e6),
        }

    # --- speaking ----------------------------------------------------------------

    def speak(self, name: str, click: int) -> None:
        """Say the text called ``name``. The page gets the words first, to know which character is
        where on its bar, and then the sound a sentence at a time."""
        self._wanted = self._saying = click
        self._keeps_audio = bool(self._panel.settings.get("keep_audio"))
        voice = self._voices[self._language(name)]
        speech = self._speech(name) if self._panel.session.shows_model_answer else Speech()
        if not speech.sentences:
            self._saying = 0
            self._send(click, {"error": "There is nothing to read here."})
            return
        words = [[word.text, word.places] for word in speech.words]
        self._send(click, {"words": words})
        self._start(lambda: self._say(voice, speech.sentences, click))

    def stop(self) -> None:
        self._wanted = 0

    def prepare(self) -> None:
        """Make the sound before you click, from the moment you start on a text: the model answers
        while you write yours, and your corrected answer once it is marked."""
        session, page = self._panel.session, self.to_page()
        usable = [name for name in self._voices if page[name]["on"] and page[name]["ready"]]
        if not session.is_started or not usable:
            self._forget_ahead()
            return
        ahead_for = (session.passage, session.feedback, self._panel.cantonese_version.text, usable)
        if self._ahead_for == ahead_for:
            return
        self._ahead_for = ahead_for
        self._keeps_audio = page["keep"]
        names = ("model", "cantonese")
        if session.feedback:  # first what stands at the top
            answered_in_cantonese = session.feedback.is_cantonese
            names = ("marked", *(reversed(names) if answered_in_cantonese else names))
            names += () if self._panel.cantonese_version.text else ("natural",)
        self._ahead = ahead = [
            (self._voices[self._language(name)], sentence)
            for name in names
            if self._language(name) in usable
            for sentence in self._speech(name).sentences
        ]
        self._start(lambda: self._make_ahead(ahead))

    def _forget_ahead(self) -> None:
        self._ahead, self._ahead_for = [], None

    def close(self) -> None:
        self.stop()
        self._forget_ahead()
        for voice in self._voices.values():
            voice.percent = None
        if self._timer:
            self._timer.cancel()
        self._start(self._unload)

    def _language(self, name: str) -> str:
        """Of the text called ``name``. The page has the same rule in ``voiceFor``."""
        feedback = self._panel.session.feedback
        is_your_answer = name in ("marked", "natural")
        in_cantonese = is_your_answer and feedback and feedback.is_cantonese
        return "cantonese" if name == "cantonese" or in_cantonese else "mandarin"

    def _speech(self, name: str) -> Speech:
        panel, session = self._panel, self._panel.session
        write = self._voices[self._language(name)].text.of_text
        if name == "model":
            answer = panel.mandarin.cleaner.clean(session.passage["chinese"])
            return write(answer, session.readings)
        if name == "cantonese":
            return write(panel.cantonese_version.text)
        return write(*session.feedback.to_say(name)) if session.feedback else Speech()

    def _say(self, voice: InstalledVoice, sentences: list[Sentence], click: int) -> None:
        self._make(voice, sentences, click)
        if self._saying == click:  # you haven't clicked another
            self._saying = 0
            self._make_ahead(self._ahead)

    def _make_ahead(self, ahead: list[tuple[InstalledVoice, Sentence]]) -> None:
        """Record these, one at a time so that a click never waits for more than one."""
        for voice, sentence in ahead:
            with self._busy:
                if self._saying or self._ahead is not ahead:
                    return  # ``_say`` goes on with it, or you have left the text
                try:
                    self._record(voice, sentence)
                except SpeechError:
                    continue  # you will see it when you click
                self._close_later()

    def _make(self, voice: InstalledVoice, sentences: list[Sentence], click: int) -> None:
        with self._busy:
            for number, sentence in enumerate(sentences, 1):
                if self._wanted != click:
                    return
                try:
                    sound = self._record(voice, sentence)
                except SpeechError as error:
                    self._send(click, {"error": str(error)})
                    return
                self._send(click, {**sound, "last": number == len(sentences)})
            self._close_later()

    def _record(self, voice: InstalledVoice, sentence: Sentence) -> dict:
        """The sound of a sentence, and when each of its characters starts and how loud it is."""
        key = (voice, *sentence.sounds)
        if key not in self._recordings:
            wav, about = self._saved_or_new(voice, sentence)
            url = "data:audio/wav;base64," + base64.b64encode(wav).decode()
            self._recordings[key] = {"url": url, **about}
            if len(self._recordings) > KEEP:
                self._recordings.popitem(last=False)
        self._recordings.move_to_end(key)
        return self._recordings[key]

    def _saved_or_new(self, voice: InstalledVoice, sentence: Sentence) -> tuple[bytes, dict]:
        # The sounds of the two voices never have the same names and tones.
        key = (voice.voice.speed, sentence.sounds, sentence.characters)
        if self._keeps_audio and (saved := self._saved.load(key)):
            return saved
        recording = voice.speak(sentence)
        about = {
            "times": [round(recording.starts[place], 3) for place in sentence.characters],
            "shape": recording.shape(sentence.characters),
        }
        if self._keeps_audio:
            self._saved.save(key, recording.wav, about)
        return recording.wav, about

    def forget_audio(self) -> None:
        """You don't want recordings on your disk any more."""
        self._panel.settings.put("keep_audio", False)
        self._keeps_audio = False

        def clear() -> None:
            with self._busy:
                self._saved.clear()
            self._on_main(self._show_state)

        self._start(clear)

    def _unload(self) -> None:
        with self._busy:
            for voice in self._voices.values():
                voice.unload()

    def _close_later(self) -> None:
        if self._timer:
            self._timer.cancel()
        self._timer = threading.Timer(CLOSE_AFTER, self._unload)
        self._timer.daemon = True
        self._timer.start()

    # --- the download ------------------------------------------------------------

    def download(self, language: str) -> None:
        voice = self._voices[language]
        if voice.percent is not None or voice.files.are_ready:
            return
        voice.percent, voice.error = 0, ""
        self._show_state()
        self._start(lambda: self._download(voice))

    def cancel_download(self, language: str) -> None:
        self._voices[language].percent = None
        self._show_state()

    def delete(self, language: str) -> None:
        self.stop()
        self._forget_ahead()
        voice = self._voices[language]

        def delete() -> None:
            with self._busy:
                voice.unload()
                voice.files.delete()
                if not any(other.files.are_ready for other in self._voices.values()):
                    self._saved.clear()
            self._on_main(self._show_state)
            self._on_main(self.prepare)  # what the other voice says

        self._start(delete)

    def _download(self, voice: InstalledVoice) -> None:
        with self._downloading:  # one that was cancelled may still be finishing
            size = voice.files.size

            def progress(done: int) -> None:
                percent = min(100 * done // size, 99)
                if voice.percent is not None and percent != voice.percent:
                    voice.percent = percent
                    self._on_main(self._show_state)

            try:
                voice.files.download(progress, cancelled=lambda: voice.percent is None)
            except Cancelled:
                return
            except SpeechError as error:
                voice.error = str(error)
            voice.percent = None
        self._on_main(self._show_state)
        self._on_main(self.prepare)

    def about(self, language: str) -> str:
        """The page of the makers of a voice."""
        return self._voices[language].voice.about

    # --- to the page -------------------------------------------------------------

    def _send(self, click: int, sound: dict) -> None:
        self._on_main(lambda: self._eval(f"gct.sound({click}, {json.dumps(sound)})"))

    def _show_state(self) -> None:
        self._eval(f"gct.voice({json.dumps(self.to_page())})")

    def _eval(self, script: str) -> None:
        if not self._panel.is_closed:
            self._panel.web.eval(script)

    @staticmethod
    def _on_main(work: Callable) -> None:
        mw.taskman.run_on_main(work)

    @staticmethod
    def _start(work: Callable) -> None:
        # Not Anki's own background jobs: Anki would wait for a download before it quits.
        threading.Thread(target=work, daemon=True).start()
