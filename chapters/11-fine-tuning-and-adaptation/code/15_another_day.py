"""The same recipe on another day. Why is it another model, and how do we stop that?"""

import json
from hashlib import sha256
from pathlib import Path

from huggingface_hub import snapshot_download

from small import ADAPTERS, EXAM, SMALL, ask_all, only, score, tune, tuned

CLOCK = 'strftime_now("%d %b %Y")'  # here, the template asks for today's date


def fixed(day):
    """The base model once more, but its template has a date that never changes."""
    copy = ADAPTERS / "fixed"
    copy.mkdir(parents=True, exist_ok=True)
    for file in Path(snapshot_download(SMALL)).iterdir():
        (copy / file.name).unlink(missing_ok=True)
        (copy / file.name).symlink_to(file.resolve())  # the weights stay where they are
    settings = copy / "tokenizer_config.json"
    content = json.loads(settings.read_text())
    if CLOCK not in content["chat_template"]:
        raise SystemExit("This template doesn't ask for the date.")
    content["chat_template"] = content["chat_template"].replace(CLOCK, f'"{day}"')
    settings.unlink()  # only the link. The original keeps its clock
    settings.write_text(json.dumps(content))
    return copy


if __name__ == "__main__":
    print(f"right, of {len(EXAM)}   first round   second round   fingerprint")
    for day in (24, 24, 25, 26, 27, 28):
        base, right = fixed(f"{day} Dec 2026"), []
        for exercises in ("train.jsonl", "more.jsonl"):
            tune("day", exercises, base=str(base))
            replies = ask_all(*tuned("day", base), [only(t["text"]) for t in EXAM])[0]
            right.append(score(replies))
        file = (ADAPTERS / "day" / "adapters.safetensors").read_bytes()
        print(f"{day} Dec 2026 {right[0]:13} {right[1]:14}   "
              f"{sha256(file).hexdigest()[:8]}", flush=True)
