# speech

Reads Mandarin and Cantonese aloud with voices that run on your computer: [MeloTTS](https://huggingface.co/myshell-ai/MeloTTS-Chinese)
and one from [Bert-VITS2 Cantonese](https://huggingface.co/hon9kon9ize/bert-vits2-cantonese).
Nothing here needs Anki.

| File | Class | Job |
| --- | --- | --- |
| `spoken_text.py` | `SpokenText` | Turns a text into sentences, words and the sound of every character |
| `spoken_mandarin.py`, `spoken_cantonese.py` | `SpokenMandarin`, `SpokenCantonese` | The same, for each language |
| `number_reader.py` | `NumberReader` | Writes 12 as 十二, so that it gets pinyin too |
| `tone_changes.py` | `ToneChanges` | The tones as they are said: 你好 is *ní hǎo* and 一个 is *yí gè* |
| `melo_sounds.py`, `cantonese_sounds.py` | `MeloSounds`, `CantoneseSounds` | How each voice writes a syllable |
| `sound.py` | `Sound` | One syllable or pause, as a voice writes it |
| `voices.py` | | The two voices: where they come from and how they are set |
| `voice.py` | `Voice` | What there is to know about a voice |
| `installed_voice.py` | `InstalledVoice` | A voice on this computer: its files, its download and its engine |
| `speech_engine.py` | `SpeechEngine` | Runs a voice: gives a recording of a sentence |
| `recording.py` | `Recording` | A sentence that was said: its sound, when each part starts and how loud it is |
| `saved_recordings.py` | `SavedRecordings` | Keeps recordings on disk, up to a limit |
| `voice_files.py` | `VoiceFiles` | Downloads, checks and deletes a voice. The voices share one engine |
| `speech_error.py` | `SpeechError` | What went wrong, in words for the panel |

## From a text to a recording

1. `SpokenText` takes the pinyin or jyutping that the panel shows. The voice gets only sounds, never characters, so it
   can't choose another reading.
2. For Mandarin, `ToneChanges` changes tones for the ear. The panel keeps the pinyin of the dictionary.
3. `SpeechEngine` makes one sentence at a time, so that the first is soon ready.

## Where the times on the bar come from

A voice works out how long each sound lasts. The Cantonese one gives that as a result. The Mandarin file doesn't, so after the
download `VoiceFiles` adds 20 bytes to the end of the file that do. `SpeechEngine` adds the lengths up.

## Connections

It uses [`mandarin`](../mandarin/README.md) and [`cantonese`](../cantonese/README.md). `ReadAloud` in [`panel`](../panel/README.md) uses it.

## Where to start

- **A syllable sounds wrong.** See `_split` in `melo_sounds.py`, or `of` in `cantonese_sounds.py`.
- **A character is read wrongly.** That is the pinyin or jyutping: see [`mandarin`](../mandarin/README.md) or [`cantonese`](../cantonese/README.md).
- **Another version of the voice.** Change the address, size and checksum in `voices.py`.
