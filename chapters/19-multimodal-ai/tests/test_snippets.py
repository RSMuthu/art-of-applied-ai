import subprocess
import sys
from importlib import import_module
from pathlib import Path

import numpy as np
import pytest

CODE = Path(__file__).parents[1] / "code"
SNIPPETS = sorted(CODE.glob("[0-9]*.py"))
VOICE = CODE.parents[2] / "build" / "models" / "kokoro-v1.0.onnx"
needs_voice = pytest.mark.skipif(not VOICE.exists(), reason="run code/11_speak.py once")


@pytest.fixture
def load(monkeypatch):
    """Import snippets by name. Other chapters have files with the same numbers."""
    monkeypatch.syspath_prepend(str(CODE))
    yield import_module
    for name in ["pages", "sound", *(p.stem for p in SNIPPETS)]:
        sys.modules.pop(name, None)


@pytest.mark.parametrize("path", SNIPPETS, ids=lambda p: p.stem)
def test_every_snippet_has_a_clean_capture(path):
    out = path.with_suffix(".out.txt").read_text()
    assert out.strip() and "Traceback" not in out


def test_the_price_table_prints_the_same_again():
    run = subprocess.run([sys.executable, CODE / "01_patches.py"], capture_output=True,
                         text=True, timeout=120)
    assert run.stdout == (CODE / "01_patches.out.txt").read_text()


def test_patches_keep_every_pixel(load):
    m = load("01_patches")
    image = np.arange(56 * 84 * 3).reshape(56, 84, 3)
    squares = m.patches(image)
    assert squares.shape == (6, 2352)
    assert (squares[1].reshape(28, 28, 3) * 255 == image[:28, 28:56]).all()


def test_tokens_follow_the_rule_and_stop_at_the_limit(load):
    m = load("01_patches")
    assert m.tokens(28, 28) == 1 and m.tokens(29, 28) == 2
    assert m.tokens(1000, 1000) == 36 * 36
    assert m.tokens(10_000, 10_000) <= m.MOST


def test_half_a_download_is_not_kept(load, monkeypatch, tmp_path):
    def cut_off(address, path):
        Path(path).write_bytes(b"half")
        raise OSError("the network is gone")

    m = load("sound")
    monkeypatch.setattr(m, "MODELS", tmp_path)
    monkeypatch.setattr(m, "urlretrieve", cut_off)
    with pytest.raises(OSError):
        m.kokoro()
    assert not (tmp_path / "kokoro-v1.0.onnx").exists()


def test_a_table_keeps_its_gaps(load):
    m = load("03_flat_or_table")
    text = m.table(m.price_list().words)
    assert "| New chain | - | 28 |" in text and "| Wash | 12 | - |" in text
    assert "New chain 28 Bleed" in m.flat(m.price_list().words)


def test_a_sum_finds_a_wrong_digit(load):
    m = load("04_does_it_add_up")
    page, truth = m.receipt(1)
    form = m.Receipt(**truth)
    assert m.check(form) == "fits"
    assert "person" in m.check(form.model_copy(update={"total": form.total + 1}))
    assert "person" in m.check(None)


def test_the_black_boxes_cover_the_private_words_and_nothing_else(load):
    m = load("06_whats_on_it")
    page = m.screenshot()
    covered, found = m.cover(page.image, page.words)
    assert found == ["mail address", "phone number", "customer"]
    assert covered.tobytes() != page.image.tobytes()
    for text, x, y, x2, y2 in page.words:
        area = np.asarray(covered.crop((int(x), int(y), int(x2), int(y2))))
        assert (area.mean() < 5) == (text in {
            "ines.moreau@kestrel.example", "Tom", "Baker,", "+353", "21", "555", "0147"})


def test_the_distance_forgives_a_slow_speaker(load):
    m = load("08_eight_questions")
    dice = np.random.default_rng(3)
    a = dice.normal(size=(20, 40))
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    b = np.roll(a, 7, axis=0)
    assert m.distance(a, np.repeat(a, 2, axis=0)) < 1e-9 < m.distance(a, b)


def test_mistakes_count_words(load):
    m = load("09_whisper")
    said = m.words("Order 2 0 9 is late")
    assert m.mistakes(said, m.words("order 209 is late")) == 0
    assert m.mistakes(said, m.words("order 2 9 is very late")) == 2


def test_patience_waits_for_the_pause(load):
    m = load("10_when_is_it_over")
    tone = np.sin(np.arange(m.RATE) / 20) * 0.3
    quiet = np.zeros(m.RATE)
    talk = np.concatenate([tone, quiet[:m.RATE // 2], tone, quiet])
    assert m.end_of_speech(talk, 0.3) == pytest.approx(1.3, abs=0.03)
    assert m.end_of_speech(talk, 0.8) == pytest.approx(3.3, abs=0.03)
    assert m.end_of_speech(quiet, 0.3) is None


@needs_voice
def test_a_new_voice_asks_a_known_question(load):
    m = load("08_eight_questions")
    known = {q: m.steps(m.speak(q)) for q in m.QUESTIONS[:3]}
    assert m.understand(m.speak("Who can help me?", "bm_george"), known)[0] == (
        "Who can help me?")


@pytest.mark.llm
def test_the_model_reads_the_screenshot(load):
    m = load("05_read_a_screen")
    assert "4117" in m.look(m.screenshot().image, m.QUESTIONS[0][0], 30)


@pytest.mark.llm
def test_the_table_answers_what_the_flat_text_cannot(load):
    m = load("03_flat_or_table")
    question, right = m.QUESTIONS[5]
    assert m.ask(m.table(m.price_list().words), question) == right
