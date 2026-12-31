import json
import shutil
from pathlib import Path

import pytest

from ticket_tuner import __main__ as cli
from ticket_tuner import steps

TRIAGE = Path(__file__).parents[1] / "triage"


@pytest.fixture
def job(tmp_path):
    for name in ("job.toml", "exam.jsonl"):
        shutil.copy(TRIAGE / name, tmp_path / name)
    return steps.Job(tmp_path)


def test_an_exam_with_an_unknown_label_is_refused(job):
    (job.folder / "exam.jsonl").write_text('{"text": "a", "label": "nonsense"}\n')
    with pytest.raises(ValueError, match="nonsense"):
        steps.Job(job.folder)


def test_a_half_written_file_is_never_used(job):
    def rows():
        yield {"text": "one"}
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        steps.save(job.work / "raw.jsonl", rows())
    assert not (job.work / "raw.jsonl").exists()


def test_a_list_becomes_single_exercises(job, monkeypatch):
    monkeypatch.setattr(steps, "ask", lambda *_, **__: (
        '1. "Why 39 dollars?"\n\n- I paid twice in 2026\n* 3 users too many'))
    rows = steps.write(job, steps.dice())
    assert len(rows) == 5 * 10 * 3
    assert [r["text"] for r in rows[:3]] == [
        "Why 39 dollars?", "I paid twice in 2026", "3 users too many"]


def test_bad_exercises_go(job, monkeypatch):
    monkeypatch.setattr(steps, "ask", lambda job, prompt, **_: (
        "bug" if "logo" in prompt.split("Text:")[1] else "billing"))
    good = {"label": "billing", "text": "Why did you take 39 dollars from my card?"}
    kept, gone = steps.clean(job, [
        good, good | {"text": good["text"] + " Why?"},
        {"label": "how_to", "text": "Where can I put the logo of our small company?"},
        {"label": "billing", "text": job.exam[0]["text"]}])
    assert kept == [good]
    assert gone == {"we've got that one": 1, "the second reader disagrees": 1,
                    "nearly in the exam": 1}


def test_the_pupil_never_asks_for_the_date(job, tmp_path, monkeypatch):
    model = tmp_path / "model"
    model.mkdir()
    asks = '{"chat_template": "{{ strftime_now(\\"%d %b %Y\\") }}"}'
    (model / "tokenizer_config.json").write_text(asks)
    (model / "model.safetensors").write_text("weights")
    monkeypatch.setattr("huggingface_hub.snapshot_download", lambda name: str(model))
    ours = steps.fixed(job)
    settings = json.loads((ours / "tokenizer_config.json").read_text())
    assert settings["chat_template"] == "{{ '24 Dec 2026' }}"
    assert (ours / "model.safetensors").read_text() == "weights"
    assert (model / "tokenizer_config.json").read_text() == asks


def test_the_gate_wants_both_skills(job):
    right = [row["label"] for row in job.exam]
    old = ["Paris.", "It's 42.", "Buenos días!", "Shakespeare", "Hot", "Thank you"]
    assert steps.grade(job, right, old)["ship"]
    assert not steps.grade(job, right, ["how_to"] * 6)["ship"]
    assert not steps.grade(job, ["bug"] * len(right), old)["ship"]


def test_a_second_run_goes_on_where_it_was(job, monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(steps, "write", lambda job, dice: calls.append("write") or [
        {"label": "bug", "text": f"The number {n} is wrong on the page"} for n in "ab"])
    monkeypatch.setattr(steps, "clean", lambda job, rows: calls.append("clean") or (
        rows, {}))

    def train(job):
        calls.append("train")
        (job.work / "adapter").mkdir()
        (job.work / "adapter" / "adapters.safetensors").write_text("")

    monkeypatch.setattr(steps, "train", train)
    monkeypatch.setattr(steps, "answers",
                        lambda job, texts, *_, **__: ["bug"] * len(texts))
    assert cli.main(job.folder) == 1  # a model that always says bug mustn't pass
    assert cli.main(job.folder) == 1
    assert calls == ["write", "clean", "train"]
    assert "don't ship it" in capsys.readouterr().out
    learned = steps.lines(job.work / "train.jsonl")
    assert len(learned) == 2 + 64  # the tickets, and the everyday requests
    assert learned[0]["messages"][1] == {"role": "assistant", "content": "bug"}
