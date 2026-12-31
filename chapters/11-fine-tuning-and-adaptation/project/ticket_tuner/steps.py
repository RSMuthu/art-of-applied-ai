"""Write exercises, clean them, train, and take the exam. Each step leaves a file."""

import json
import os
import random
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import yaml

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

litellm.suppress_debug_info = True


class Job:
    """A folder with job.toml and exam.jsonl. Everything we make goes into work/."""

    def __init__(self, folder):
        self.folder = Path(folder).resolve()
        self.work = self.folder / "work"
        self.work.mkdir(exist_ok=True)
        self.plan = tomllib.loads((self.folder / "job.toml").read_text())
        self.labels = list(self.plan["labels"])
        self.exam = lines(self.folder / "exam.jsonl")
        if unknown := {row["label"] for row in self.exam} - set(self.labels):
            raise ValueError(f"exam.jsonl has labels that job.toml doesn't know: "
                             f"{', '.join(sorted(unknown))}")
        self.teacher = os.getenv("COURSE_MODEL", self.plan["teacher"])
        self.pupil = os.getenv("COURSE_TUNE", self.plan["pupil"])


def lines(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def save(path, rows):
    """A file is there completely, or not at all. So a crash can't leave half of one."""
    half = path.with_suffix(".half")
    half.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    half.replace(path)


def ask(job, prompt, temperature=0.0, most=100, **more):
    reply = litellm.completion(
        model=job.teacher, temperature=temperature, max_tokens=most, timeout=120,
        messages=[{"role": "user", "content": prompt}], **more)
    return (reply.choices[0].message.content or "").strip()


def write(job, dice):
    """The teacher writes ten at a time, so that it doesn't write the same one again."""
    plan, rows = job.plan, []
    for label, about in plan["labels"].items():
        for _ in range(plan["tens"]):
            prompt = (f"{plan['write']}\nAll of them are about {about['means']}, for "
                      f"example {', '.join(dice.sample(about['topics'], 3))}.\n"
                      "One on each line, without numbers. Nothing else.")
            said = ask(job, prompt, temperature=1.0, most=500,
                       seed=dice.randrange(10**6))
            for line in said.splitlines():
                text = re.sub(r'^\s*(\d+[.)]|[-*•])?[\s"]*', "", line).rstrip('" ')
                if text:
                    rows.append({"label": label, "text": text})
    return rows


def alike(a, b):
    a, b = (set(re.findall(r"\w{3,}", text.lower())) for text in (a, b))
    return len(a & b) / max(len(a | b), 1)


def clean(job, rows):
    """What stays, and why the others had to go."""
    kept, gone = [], {}
    rules = "\n".join(f"- {k}: {v['means']}" for k, v in job.plan["labels"].items())
    for row in rows:
        why = None
        if any(alike(row["text"], other["text"]) > 0.5 for other in job.exam):
            why = "nearly in the exam"
        elif any(alike(row["text"], other["text"]) > 0.6 for other in kept):
            why = "we've got that one"
        else:
            second = ask(job, f"Labels:\n{rules}\n\nText: {row['text']}\n\n"
                              "Which label fits? Reply with the label only.", most=12)
            if second.strip(" .") != row["label"]:
                why = "the second reader disagrees"
        if why:
            gone[why] = gone.get(why, 0) + 1
        else:
            kept.append(row)
    return kept, gone


def everyday(job):
    """Old skills, in the pupil's own words. Without them, it forgets them."""
    plan = job.plan["everyday"]
    asks = [ask.format(about) for ask in plan["asks"] for about in plan["about"]]
    return [{"text": ask, "label": reply}
            for ask, reply in zip(asks, answers(job, asks, most=100), strict=True)]


def chat(row):
    return {"messages": [{"role": "user", "content": row["text"]},
                         {"role": "assistant", "content": row["label"]}]}


def fixed(job):
    """The pupil, but with one date in its template for all days. It would write today's
    above each text, and then the same exercises make another model tomorrow."""
    from huggingface_hub import snapshot_download
    ours = job.work / "pupil"
    ours.mkdir(exist_ok=True)
    for file in Path(snapshot_download(job.pupil)).iterdir():
        copy = ours / file.name
        copy.unlink(missing_ok=True)
        if file.name in ("tokenizer_config.json", "chat_template.jinja"):
            copy.write_text(re.sub(r"strftime_now\(.*?\)", f"'{job.plan['date']}'",
                                   file.read_text()))
        else:  # the weights stay where they are
            copy.symlink_to(file.resolve())
    return ours


def train(job):
    """soup-cli does the work. Its measurements stay in our folder."""
    out = job.work / "adapter"
    shutil.rmtree(out, ignore_errors=True)
    recipe = job.work / "soup.yaml"
    recipe.write_text(yaml.safe_dump({
        "base": str(fixed(job)), "backend": "mlx", "task": "sft", "output": "./adapter",
        "data": {"train": "./train.jsonl", "format": "chatml", "val_split": 0.1},
        "training": job.plan["training"]}, sort_keys=False))
    done = subprocess.run(
        [Path(sys.executable).with_name("soup"), "--no-telemetry", "train", "--config",
         recipe.name, "--yes"], cwd=job.work, capture_output=True, text=True,
        env=os.environ | {"SOUP_NO_AUDIT_LOG": "1",
                          "SOUP_DB_PATH": str(job.work / "runs.db")})
    if done.returncode:
        said = (done.stdout + done.stderr)[-800:]
        raise RuntimeError(f"soup-cli has given up:\n{said}")


def answers(job, texts, adapter=None, most=20):
    from mlx_lm import batch_generate, load  # needs a Mac with Apple's chip
    model, tokenizer = load(str(fixed(job)), adapter_path=adapter and str(adapter))
    ids = [tokenizer.apply_chat_template([{"role": "user", "content": text}],
                                         add_generation_prompt=True) for text in texts]
    return [t.strip() for t in batch_generate(model, tokenizer, ids,
                                              max_tokens=most).texts]


def grade(job, replies, basics):
    """The new skill, and the old ones. Both have to be good enough."""
    right = sum(r == row["label"] for r, row in zip(replies, job.exam, strict=True))
    known = sum(re.search(want, r, re.I) is not None for r, want in
                zip(basics, job.plan["basics"].values(), strict=True))
    need = job.plan["gate"]
    return {"right": right, "of": len(job.exam), "basics": known,
            "of_basics": len(basics),
            "ship": right >= need["right"] and known >= need["basics"]}


def dice():
    return random.Random(11)
