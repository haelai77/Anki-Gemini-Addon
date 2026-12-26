# speech

Reads Mandarin aloud with a voice that runs on your computer, [MeloTTS](https://huggingface.co/myshell-ai/MeloTTS-Chinese).
Nothing here needs Anki.

| File | Class | Job |
| --- | --- | --- |
| `spoken_text.py` | `SpokenText` | Turns a text into sentences, words and the sound of every character |
| `number_reader.py` | `NumberReader` | Writes 12 as 十二, so that it gets pinyin too |
| `tone_changes.py` | `ToneChanges` | The tones as they are said: 你好 is *ní hǎo* and 一个 is *yí gè* |
| `melo_sounds.py` | `MeloSounds` | How the voice writes each syllable |
| `speech_engine.py` | `SpeechEngine` | Runs the voice: gives a recording of a sentence |
| `recording.py` | `Recording` | A sentence that was said: its sound, when each part starts and how loud it is |
| `saved_recordings.py` | `SavedRecordings` | Keeps recordings on disk, up to a limit |
| `voice_files.py` | `VoiceFiles` | Downloads, checks and deletes the voice |
| `speech_error.py` | `SpeechError` | What went wrong, in words for the panel |

## From a text to a recording

1. `SpokenText` takes the pinyin that the panel shows. The voice gets only sounds, never characters, so it
   can't choose another reading.
2. `ToneChanges` changes tones for the ear. The panel keeps the pinyin of the dictionary.
3. `SpeechEngine` makes one sentence at a time, so that the first is soon ready.

## Where the times on the bar come from

The voice works out how long each sound lasts, but its file doesn't list that as a result. After the
download, `VoiceFiles` adds 20 bytes to the end of the file that do. `SpeechEngine` adds the lengths up.

## Connections

It uses [`mandarin`](../mandarin/README.md). `ReadAloud` in [`panel`](../panel/README.md) uses it.

## Where to start

- **A syllable sounds wrong.** See `_split` in `melo_sounds.py`.
- **A character is read wrongly.** That is the pinyin: see [`mandarin`](../mandarin/README.md).
- **Another version of the voice.** Change the address, size and checksum in `voice_files.py`.
