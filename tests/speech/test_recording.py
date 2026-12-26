import io
import unittest
import wave

from gemini_chinese_tutor.speech.recording import RATE, Recording


class RecordingTest(unittest.TestCase):
    def setUp(self):
        # Half a second of silence, half a second loud, half a second at half that.
        half = RATE // 2
        self.recording = Recording([0.0] * half + [0.2, -0.2] * (half // 2) + [0.1] * half, [0, 0.5, 1])

    def test_wav(self):
        with wave.open(io.BytesIO(self.recording.wav)) as wav:
            self.assertEqual((wav.getframerate(), wav.getnframes()), (RATE, RATE * 3 // 2))

    def test_shape_for_the_bar(self):
        silent, loud, softer = self.recording.shape([0, 1, 2])
        self.assertEqual({*silent}, {0})
        self.assertEqual({*loud}, {99})
        self.assertEqual({*softer}, {49})
        self.assertEqual(len(self.recording.shape([1])), 1)

    def test_nothing_but_silence_or_hardly_any_sound(self):
        self.assertEqual({*Recording([0.0] * 100, [0]).shape([0])[0]}, {0})
        self.assertEqual(len(Recording([0.5] * 3, [0]).shape([0])[0]), 24)
