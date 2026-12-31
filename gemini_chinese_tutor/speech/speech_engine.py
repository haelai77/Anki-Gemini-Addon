"""Runs a voice, through the C interface of ONNX Runtime.

Its Python package would have to fit Anki's version of Python. The C interface works with any.
"""

from __future__ import annotations

import ctypes
import os
import sys
from array import array
from collections.abc import Sequence
from ctypes import POINTER, byref, c_char_p, c_int, c_int64, c_size_t, c_uint32, c_void_p
from itertools import accumulate
from pathlib import Path

from .recording import RATE, Recording
from .sound import Sound
from .speech_error import SpeechError
from .voice import Voice

_STEP = 512  # samples: the voice counts how long a sound lasts in these
_LEAD = 3000  # samples to keep before the first sound, because its consonant can come early
_THREADS = min(4, os.cpu_count() or 1)  # more hardly makes it faster
_INTERFACE = 17  # the version of the interface that the numbers below belong to
# Where each function is in the interface. New versions only add functions at its end.
_FUNCTIONS = {
    "GetErrorMessage": 2,
    "CreateEnv": 3,
    "CreateSession": 7,
    "Run": 9,
    "CreateSessionOptions": 10,
    "SetIntraOpNumThreads": 24,
    "CreateTensorWithDataAsOrtValue": 49,
    "GetTensorMutableData": 51,
    "GetTensorShapeElementCount": 64,
    "GetTensorTypeAndShape": 65,
    "CreateCpuMemoryInfo": 69,
    "ReleaseEnv": 92,
    "ReleaseStatus": 93,
    "ReleaseMemoryInfo": 94,
    "ReleaseSession": 95,
    "ReleaseValue": 96,
    "ReleaseTensorTypeAndShapeInfo": 99,
    "ReleaseSessionOptions": 100,
}
_FLOAT, _INT64 = 1, 7  # kinds of numbers, as the interface calls them


class _Base(ctypes.Structure):
    _fields_ = [("GetApi", ctypes.CFUNCTYPE(c_void_p, c_uint32)), ("GetVersionString", c_void_p)]


class SpeechEngine:
    """The loaded voice. It takes up memory until ``close``."""

    def __init__(self, library_file: Path, model: Path, voice: Voice) -> None:
        self._voice = voice
        try:
            library = ctypes.CDLL(str(library_file))
        except OSError as error:
            raise SpeechError("The voice doesn't work on this computer.") from error
        library.OrtGetApiBase.restype = POINTER(_Base)
        interface = library.OrtGetApiBase().contents.GetApi(_INTERFACE)
        self._functions = ctypes.cast(interface, POINTER(c_void_p))
        self._env, self._session, self._memory = c_void_p(), c_void_p(), c_void_p()
        options = c_void_p()
        path = str(model)
        try:
            self._call("CreateEnv", c_int(3), c_char_p(b"voice"), byref(self._env))
            self._call("CreateCpuMemoryInfo", c_int(1), c_int(0), byref(self._memory))
            self._call("CreateSessionOptions", byref(options))
            self._call("SetIntraOpNumThreads", options, c_int(_THREADS))
            path = ctypes.c_wchar_p(path) if sys.platform == "win32" else c_char_p(os.fsencode(path))
            self._call("CreateSession", self._env, path, options, byref(self._session))
        except SpeechError:
            self.close()
            raise
        finally:
            self._release("SessionOptions", options)

    def speak(self, sounds: Sequence[Sound]) -> Recording:
        """Its parts are the sounds."""
        voice = self._voice
        edge = [voice.edge] if voice.edge else []
        numbers, tones, firsts = [0], [0], []
        for sound in (*edge, *sounds, *edge):
            firsts.append(len(numbers))
            for name, tone in zip(sound.names, sound.tones):
                numbers += [voice.numbers[name], 0]  # it wants a 0 between all the sounds
                tones += [tone, 0]
        samples, lengths = self._run(
            {
                b"x": (_INT64, numbers, (1, len(numbers))),
                b"x_lengths": (_INT64, [len(numbers)], (1,)),
                b"tones": (_INT64, tones, (1, len(tones))),
                b"sid": (_INT64, [voice.speaker], (1,)),
                b"noise_scale": (_FLOAT, [voice.variety], (1,)),
                b"length_scale": (_FLOAT, [1 / voice.speed], (1,)),
                b"noise_scale_w": (_FLOAT, [voice.rhythm_variety], (1,)),
            },
            (b"y", voice.lengths),
        )
        starts = list(accumulate(lengths, initial=0))
        places = [int(starts[first]) * _STEP for first in firsts[len(edge) : len(edge) + len(sounds)]]
        silence = max(places[0] - _LEAD, 0) if edge else 0  # half a second, which feels slow
        return Recording(samples[silence:], [(place - silence) / RATE for place in places])

    def close(self) -> None:
        for kind, thing in (
            ("Session", self._session),
            ("MemoryInfo", self._memory),
            ("Env", self._env),
        ):
            self._release(kind, thing)

    def _run(self, inputs: dict[bytes, tuple], outputs: tuple[bytes, ...]) -> list[array]:
        given, made = (c_void_p * len(inputs))(), (c_void_p * len(outputs))()
        numbers = []  # the engine reads from these, so they have to stay until it is done
        try:
            for place, (kind, values, shape) in enumerate(inputs.values()):
                data = array("q" if kind == _INT64 else "f", values)
                numbers.append(data)
                address, count = data.buffer_info()
                self._call(
                    "CreateTensorWithDataAsOrtValue", self._memory, c_void_p(address),
                    c_size_t(count * data.itemsize), (c_int64 * len(shape))(*shape),
                    c_size_t(len(shape)), c_int(kind), byref(given, place * ctypes.sizeof(c_void_p)),
                )  # fmt: skip
            self._call(
                "Run", self._session, None, (c_char_p * len(inputs))(*inputs), given,
                c_size_t(len(inputs)), (c_char_p * len(outputs))(*outputs), c_size_t(len(outputs)),
                made,
            )  # fmt: skip
            return [self._floats(c_void_p(value)) for value in made]
        finally:
            for value in (*given, *made):
                self._release("Value", c_void_p(value))

    def _floats(self, value: c_void_p) -> array:
        """The numbers in a result."""
        shape, count, data = c_void_p(), c_size_t(), c_void_p()
        self._call("GetTensorTypeAndShape", value, byref(shape))
        try:
            self._call("GetTensorShapeElementCount", shape, byref(count))
        finally:
            self._release("TensorTypeAndShapeInfo", shape)
        self._call("GetTensorMutableData", value, byref(data))
        return array("f", ctypes.string_at(data, count.value * 4))

    def _call(self, name: str, *arguments) -> None:
        """Everything but releasing returns nothing, or what went wrong."""
        function = ctypes.CFUNCTYPE(c_void_p, *map(_kind, arguments))(
            self._functions[_FUNCTIONS[name]]
        )
        problem = function(*arguments)
        if problem:
            message = ctypes.CFUNCTYPE(c_char_p, c_void_p)(
                self._functions[_FUNCTIONS["GetErrorMessage"]]
            )(problem)
            self._release("Status", c_void_p(problem))
            print("Reading aloud:", message.decode(errors="replace"))
            raise SpeechError("The voice doesn't work. Delete it in the settings, then try again.")

    def _release(self, kind: str, thing: c_void_p) -> None:
        if thing.value:
            ctypes.CFUNCTYPE(None, c_void_p)(self._functions[_FUNCTIONS[f"Release{kind}"]])(thing)
            thing.value = None


def _kind(argument):
    """What to tell ctypes about an argument. Numbers keep their size, the rest are addresses."""
    simple = (c_int, c_size_t, c_char_p, ctypes.c_wchar_p)
    return type(argument) if isinstance(argument, simple) else c_void_p
