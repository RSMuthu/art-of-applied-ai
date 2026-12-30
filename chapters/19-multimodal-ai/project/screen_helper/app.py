"""uv run fastapi dev project/screen_helper/app.py, and open http://127.0.0.1:8000"""

import base64
import json
import time
from functools import cache
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, Response, StreamingResponse

from screen_helper import core

app = FastAPI()
MOST_BYTES = 10_000_000
WAIT = "One moment, I'm having a look."


@app.get("/")
def page():
    return HTMLResponse((Path(__file__).parent / "page.html").read_text())


@cache
def wait_sound():
    return core.speak(WAIT)


@app.get("/wait.wav")
def wait():
    """The page plays this at once, so nobody sits in silence while the model thinks."""
    return Response(wait_sound(), media_type="audio/wav")


def read(upload):
    data = upload.file.read(MOST_BYTES + 1)
    if len(data) > MOST_BYTES:
        raise HTTPException(413, "The file is too large.")
    return data


@app.post("/ask")
def ask(picture: UploadFile = File(), sound: UploadFile | None = File(None),
        question: str = Form("", max_length=500)):
    """One line of JSON for each sentence. Nothing is stored, the log has only times."""
    start = time.perf_counter()
    try:
        image = core.prepare(read(picture))
        asked = question.strip() or (core.hear(read(sound)) if sound else "")
    except core.Unusable as error:
        raise HTTPException(422, str(error)) from error
    if not asked:
        raise HTTPException(422, "Type a question, or record one.")

    def lines():
        yield json.dumps({"question": asked}) + "\n"
        for sentence in core.sentences(core.look(image, asked)):
            sound = base64.b64encode(core.speak(sentence)).decode()
            yield json.dumps({"sentence": sentence, "wav": sound,
                              "after": round(time.perf_counter() - start, 1)}) + "\n"

    return StreamingResponse(lines(), media_type="application/x-ndjson")
