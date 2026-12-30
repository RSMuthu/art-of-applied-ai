"""How many exercises are enough? And what if the model has only one thing to decide?"""

import importlib
import json

from small import DATA, EXAM, RIGHT, ask_all, only, rows, score, tune, tuned

if __name__ == "__main__":
    chat = importlib.import_module("03_clean_data").chat
    good = (DATA / "more.jsonl").read_text().splitlines()
    raw = [chat(row) for row in rows(DATA / "raw.jsonl")]
    single = [json.dumps({"messages": [q, a | {"content": a["content"].split()[0]}]})
              for q, a in (json.loads(line)["messages"] for line in good)]
    steps = 3 * len(good)  # everybody sees this many exercises, some of them often
    print(f"exercises            both right   category right   of {len(EXAM)}")
    for name, some in ((f"{len(raw)}, as written", raw), ("50 good ones", good[:50]),
                       ("150 good ones", good[:150]), (f"{len(good)} good ones", good),
                       (f"{len(good)}, category only", single)):
        (DATA / "some.jsonl").write_text("\n".join(some) + "\n")
        tune("some", "some.jsonl", epochs=max(1, round(steps / len(some))))
        replies = ask_all(*tuned("some"), [only(t["text"]) for t in EXAM])[0]
        category = sum(reply.split()[:1] == right.split()[:1]
                       for reply, right in zip(replies, RIGHT))
        both = "-" if some is single else score(replies)
        print(f"{name:20} {both:>10} {category:16}", flush=True)
    (DATA / "some.jsonl").unlink()
