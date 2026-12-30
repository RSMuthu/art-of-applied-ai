import base64
import io
import json
import wave

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image
from screen_helper import app, core


def picture(size=(2240, 1400), kind="PNG", **more):
    file = io.BytesIO()
    Image.new("RGB", size, "white").save(file, kind, **more)
    return file.getvalue()


def recording(seconds, loud=0.0):
    file, count = io.BytesIO(), int(seconds * 16_000)
    noise = np.random.default_rng(1).normal(0, loud, count) if loud else np.zeros(count)
    with wave.open(file, "wb") as wav:
        wav.setparams((1, 2, 16_000, count, "NONE", ""))
        wav.writeframes((noise * 32767).astype("<i2").tobytes())
    return file.getvalue()


@pytest.fixture
def client(monkeypatch):
    seen = {}

    def look(image, question):
        seen.update(image=image, question=question)
        yield from ("The printer is off", "line. Press", " Retry. That's all")

    monkeypatch.setattr(core, "look", look)
    monkeypatch.setattr(core, "speak", lambda text: b"RIFF" + text.encode())
    monkeypatch.setattr(core, "hear", lambda data: "What happened?")
    app.wait_sound.cache_clear()
    client = TestClient(app.app)
    client.seen = seen
    yield client
    app.wait_sound.cache_clear()


def ask(client, files=None, **data):
    return client.post("/ask", files={"picture": picture()} | (files or {}), data=data)


def test_each_sentence_comes_with_its_sound(client):
    reply = ask(client, question="What now?")
    first, *rest = map(json.loads, reply.text.splitlines())
    assert first == {"question": "What now?"}
    assert [r["sentence"] for r in rest] == [
        "The printer is offline.", "Press Retry.", "That's all"]
    assert base64.b64decode(rest[1]["wav"]) == b"RIFFPress Retry."


def test_the_model_gets_a_small_picture_without_its_history(client):
    exif = Image.Exif()
    exif[0x010F] = "Phone 12"
    ask(client, {"picture": picture(kind="JPEG", exif=exif)}, question="What now?")
    image = Image.open(io.BytesIO(client.seen["image"]))
    assert image.size == (1120, 700)
    assert not image.getexif() and b"Phone 12" not in client.seen["image"]


def test_a_typed_question_wins_over_a_spoken_one(client):
    ask(client, {"sound": recording(1)}, question="typed")
    assert client.seen["question"] == "typed"
    ask(client, {"sound": recording(1)})
    assert client.seen["question"] == "What happened?"


@pytest.mark.parametrize("files, data, code", [
    ({"picture": b"not a picture"}, {"question": "?"}, 422),
    ({"picture": b"<svg xmlns='http://www.w3.org/2000/svg'/>"}, {"question": "?"}, 422),
    ({"picture": b"0" * 10_000_001}, {"question": "?"}, 413),
    ({}, {}, 422),
    ({}, {"question": "?" * 501}, 422),
])
def test_what_we_cannot_use_never_reaches_a_model(client, files, data, code):
    assert ask(client, files, **data).status_code == code
    assert not client.seen


def test_a_huge_picture_is_refused_before_it_is_unpacked(monkeypatch):
    monkeypatch.setattr(core, "MOST_PIXELS", 1000)
    with pytest.raises(core.Unusable, match="too large"):
        core.prepare(picture((100, 100)))


def test_the_waiting_sentence_is_only_made_once(client, monkeypatch):
    first = client.get("/wait.wav")
    monkeypatch.setattr(core, "speak", lambda text: b"new")
    assert client.get("/wait.wav").content == first.content


def test_sentences_with_numbers_and_codes_stay_whole():
    text = "Wait 1.5 minutes. Error E-4117 is gone! Is it?"
    assert list(core.sentences(text)) == [
        "Wait 1.5 minutes.", "Error E-4117 is gone!", "Is it?"]


def test_a_recording_that_is_too_long_or_broken():
    with pytest.raises(core.Unusable, match="less than 30"):
        core.hear(recording(31))
    with pytest.raises(core.Unusable, match="can't play"):
        core.hear(b"no sound")


@pytest.mark.llm
def test_the_real_chain():
    page = Image.new("RGB", (800, 300), "white")
    from PIL import ImageDraw
    ImageDraw.Draw(page).text((40, 100), "Error E-4117: paper is empty",
                              font_size=40, fill="black")
    file = io.BytesIO()
    page.save(file, "PNG")
    sound = core.speak("Which error code do you see?")
    with TestClient(app.app) as client:
        reply = client.post("/ask", files={"picture": file.getvalue(), "sound": sound})
    first, *rest = map(json.loads, reply.text.splitlines())
    assert "code" in first["question"].lower()
    assert "4117" in " ".join(r["sentence"] for r in rest)
    assert all(base64.b64decode(r["wav"]).startswith(b"RIFF") for r in rest)


@pytest.mark.llm
def test_whisper_says_nothing_when_nobody_speaks():
    for loud in (0, 0.05):
        with pytest.raises(core.Unusable, match="didn't hear"):
            core.hear(recording(5, loud))
