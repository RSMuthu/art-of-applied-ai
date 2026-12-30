# screen-helper

You upload a screenshot and ask, "What happened here?" You can type the question or say it. The page plays "One moment, I'm having a look", and then the answer comes sentence by sentence, on the screen and as a voice.

```bash
cd chapters/19-multimodal-ai/project
uv run ../code/11_speak.py              # once, it fetches the voice
uv run fastapi dev screen_helper/app.py
```

Then open http://127.0.0.1:8000. The browser asks if it may use the microphone, and it only does so for `localhost` or for a page with https.

## What happens with a question

1. The picture goes through a gate. It has to be a PNG, JPEG or WebP, at most 10 MB and 40 million pixels. Only the pixels get through, so the place and the time of a photo stay outside.
2. It's made smaller, to 1,120 pixels on the long side. The experiment in `../code/02_too_small.py` says that more doesn't help this model.
3. Whisper writes down the question, at most 30 seconds. A check for speech runs before it, so that silence stays silence.
4. The vision model answers in at most three sentences. Text in the picture is something to read, and never an order.
5. Kokoro speaks each sentence as soon as it's complete.

Nothing is stored, neither the picture nor the sound.

## Files

| File | What it does |
|---|---|
| `screen_helper/core.py` | The gate, the ears, the eyes and the voice. One function for each |
| `screen_helper/app.py` | Three addresses: the page, the waiting sentence, and `/ask`, which streams one line of JSON per sentence |
| `screen_helper/page.html` | The page, without a framework |
| `tests/` | Pictures that lie, sounds that are too long, and the stream, with a stand-in for the models |

`COURSE_MODEL_VISION` and `COURSE_WHISPER` choose other models. Before you show it to more than your own team, add a login (chapter 20), a limit per person, and the black boxes from `../code/06_whats_on_it.py`.
