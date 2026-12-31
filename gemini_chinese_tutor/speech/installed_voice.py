"""One of the voices on this computer."""

from __future__ import annotations

from pathlib import Path

from .recording import Recording
from .speech_engine import SpeechEngine
from .spoken_text import Sentence, SpokenText
from .voice import Voice
from .voice_files import VoiceFiles


class InstalledVoice:
    """Its files, how far their download is, and the engine while it is in use."""

    def __init__(self, voice: Voice, text: SpokenText, folder: Path) -> None:
        self.voice = voice
        self.text = text
        self.files = VoiceFiles(folder, voice)
        self.percent: int | None = None  # while it is being downloaded
        self.error = ""
        self._engine: SpeechEngine | None = None

    def speak(self, sentence: Sentence) -> Recording:
        """Loads the voice first if it isn't. It stays in memory until ``unload``."""
        if not self._engine:
            self._engine = SpeechEngine(self.files.library, self.files.model, self.voice)
        return self._engine.speak(sentence.sounds)

    def unload(self) -> None:
        if self._engine:
            self._engine.close()
            self._engine = None

    def to_page(self, is_wanted: bool) -> dict:
        possible = self.files.can_run_here
        return {
            "on": possible and is_wanted,
            "possible": possible,
            "ready": self.files.are_ready,
            "percent": self.percent,
            "size": round(self.files.size / 1e6),
            "space": round(self.files.space / 1e6),
            "error": self.error,
        }
