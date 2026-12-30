"""What this chapter's snippets share: the exam, the small model and the score."""

import json
import os
import shutil
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import yaml

CHAPTERS = Path(__file__).resolve().parents[2]
FIVE = CHAPTERS / "05-prompt-engineering"
DATA = Path(__file__).resolve().parents[1] / "data"
sys.path.insert(0, str(FIVE / "project"))
from triage import core  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
SMALL = os.getenv("COURSE_TUNE", "mlx-community/Llama-3.2-1B-Instruct-4bit")
ADAPTERS = DATA.with_name("adapters")
# soup-cli would keep a log and its measurements in your home folder. Not with us
OURS = {"SOUP_NO_AUDIT_LOG": "1", "SOUP_DB_PATH": str(ADAPTERS / "runs.db")}
core.litellm.suppress_debug_info = True


def rows(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line]


EXAM = rows(FIVE / "data" / "tickets.jsonl")  # chapter 5's 40 tickets
RIGHT = [f"{t['category']} {t['urgency']}" for t in EXAM]


def ask_all(model, tokenizer, chats, most=20):
    """All questions at once. Returns the texts and the tokens that went in."""
    from mlx_lm import batch_generate  # only here: it needs a Mac with Apple's chip
    ids = [tokenizer.apply_chat_template(c, add_generation_prompt=True) for c in chats]
    out = batch_generate(model, tokenizer, ids, max_tokens=most, verbose=False)
    return [t.strip() for t in out.texts], sum(map(len, ids))


def only(ticket):
    """No instructions at all. The model has to know what we want."""
    return [{"role": "user", "content": ticket}]


def two_words(reply):
    """'bug high' from a JSON reply, or from the two words themselves."""
    try:
        found = core.Labels.model_validate_json(core.last_json(reply))
        return f"{found.category} {found.urgency}"
    except ValueError:
        return " ".join(reply.split()[:2])


def score(replies):
    return sum(two_words(r) == right for r, right in zip(replies, RIGHT))


def tune(name, train="train.jsonl", **changes):
    """Runs soup-cli with triage.yaml and a few changes."""
    recipe = yaml.safe_load((DATA.parent / "triage.yaml").read_text())
    recipe["output"] = f"./adapters/{name}"
    recipe["data"]["train"] = f"./data/{train}"
    for key, value in changes.items():
        where = recipe if key in ("base", "task") else recipe[
            "data" if key in ("format", "val_split") else "training"]
        where[key] = value
    config = ADAPTERS / f"{name}.yaml"
    ADAPTERS.mkdir(exist_ok=True)
    config.write_text(yaml.safe_dump(recipe, sort_keys=False))
    shutil.rmtree(config.with_suffix(""), ignore_errors=True)
    soup("--no-telemetry", "train", "--config", f"adapters/{name}.yaml", "--yes")


def curves():
    """What the last training has measured: step, exercises, new tickets."""
    with closing(sqlite3.connect(OURS["SOUP_DB_PATH"])) as db:
        return db.execute(
            "SELECT step, min(loss), min(val_loss) FROM metrics WHERE run_id = "
            "(SELECT run_id FROM runs ORDER BY created_at DESC LIMIT 1) "
            "GROUP BY step HAVING step > 0 ORDER BY step").fetchall()


def soup(*command):
    run = subprocess.run([Path(sys.executable).with_name("soup"), *command],
                         cwd=DATA.parent, env=os.environ | OURS,
                         capture_output=True, text=True)
    if run.returncode:
        raise SystemExit(run.stdout[-1500:] + run.stderr[-1500:])


def tuned(name, base=SMALL):
    from mlx_lm import load
    return load(str(base), adapter_path=str(ADAPTERS / name))
