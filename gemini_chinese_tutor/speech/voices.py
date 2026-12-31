"""The two voices."""

from __future__ import annotations

from .cantonese_sounds import NUMBERS as CANTONESE_NUMBERS
from .cantonese_sounds import CantoneseSounds
from .melo_sounds import NUMBERS as MELO_NUMBERS
from .voice import Download, Voice

# This voice works out how long each sound lasts but keeps it to itself. A model file can be added
# to at its end, and this adds one line to its list of results.
_LENGTHS = b"/Ceil_output_0"
_ALSO_GIVE_LENGTHS = b"\x3a\x12\x62\x10\x0a\x0e" + _LENGTHS

MANDARIN = Voice(
    about="https://huggingface.co/myshell-ai/MeloTTS-Chinese",
    model=Download(
        "https://huggingface.co/csukuangfj/vits-melo-tts-zh_en/resolve/"
        "a0d5c6a264c0ef92d70d8661d8cc502d79627cd6/model.onnx",
        170429550,
        "bf30582eb1b012250a35b1a4a80e7dfbcf8485e7bb9de0d95efbbeef0e4ad86d",
        copy="https://github.com/haelai77/Anki-Gemini-Addon/releases/download/mandarin-voice-1/"
        "mandarin.onnx",
    ),
    file="model.onnx",
    lengths=_LENGTHS,
    addition=_ALSO_GIVE_LENGTHS,
    numbers=MELO_NUMBERS,
    speaker=1,
    speed=0.9,
    variety=0.667,
    rhythm_variety=0.8,
)
# Made with tools/convert_cantonese_voice.py.
CANTONESE = Voice(
    about="https://huggingface.co/hon9kon9ize/bert-vits2-cantonese",
    model=Download(
        "https://github.com/haelai77/Anki-Gemini-Addon/releases/download/cantonese-voice-1/"
        "cantonese.onnx",
        100541118,
        "985152b811dbda514fa468c9f940337ea99e7b19956728cda455d8f0ad261e8e",
    ),
    file="cantonese.onnx",
    lengths=b"lengths",
    numbers=CANTONESE_NUMBERS,
    speaker=0,
    speed=1,
    variety=0.5,
    rhythm_variety=0.6,
    edge=CantoneseSounds.EDGE,
)
