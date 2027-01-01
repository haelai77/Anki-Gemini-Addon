# gemini

Everything that is sent to Google's Gemini, and what comes back. Nothing here needs Anki.

| File | Class | Job |
| --- | --- | --- |
| `tutor.py` | `Tutor` | The three things Gemini is asked: write a text, check an answer (in Mandarin or Cantonese), translate to Cantonese |
| `prompts.py` | none, only texts | The wording of every request, the shape of the replies and the difficulties |
| `gemini_client.py` | `GeminiClient` | Sends a request. If a model is busy or used up, tries the next |
| `gemini_model.py` | `GeminiModel` | The models, their free limits and their order |
| `model_usage.py` | `ModelUsage` | Counts today's requests, in `user_files/usage.json` |
| `gemini_error.py` | `GeminiError` | A problem, in words that can be shown to you |

## Connections

It uses no other folder. `practice` turns the replies into what you see, and `panel` runs the requests in
the background.

## Where to start

- **Change what Gemini is told.** Edit `prompts.py`.
- **Add a model, or change the recommended order.** Edit `MODELS` in `gemini_model.py`.
- **Change which of Google's models people can add themselves.** See `_writes_texts` in `gemini_client.py`.
- **Google answers with a new kind of error.** See `_raise_problem` in `gemini_client.py`.
