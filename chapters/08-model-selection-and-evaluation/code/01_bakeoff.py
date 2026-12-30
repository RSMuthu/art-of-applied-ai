"""One eval set, three local models: who is good enough, and how fast?"""

import json
import os
import sys
import time
from collections import Counter
from pathlib import Path

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from cases import CASES, right  # noqa: E402

MODELS = os.getenv("BAKEOFF_MODELS", "ollama_chat/llama3.1:8b,ollama_chat/mistral,"
                   "ollama_chat/nemotron-3-nano:30b").split(",")
RESULTS = Path(__file__).with_name("results.json")


def run(model, case):
    start = time.perf_counter()
    reply = litellm.completion(
        model=model, temperature=0, max_tokens=1500, timeout=300, num_ctx=2048,
        messages=[{"role": "user", "content": case["prompt"]}])
    text = reply.choices[0].message.content or ""
    return {"ok": right(case, text), "seconds": round(time.perf_counter() - start, 2),
            "tokens": reply.usage.completion_tokens, "kind": case["kind"],
            "text": text}


if __name__ == "__main__":
    results = {}
    for _ in range(2):  # other programs slow a model down, so the faster time counts
        for model in MODELS:
            run(model, CASES[0])  # load it, off the clock
            rows = [run(model, case) for case in CASES]
            for row, last in zip(rows, results.get(model, rows)):
                row["seconds"] = min(row["seconds"], last["seconds"])
            results[model] = rows
    RESULTS.write_text(json.dumps(results, indent=1))

    print("model                 easy   medium   hard   all   s per answer   "
          "tokens written")
    for model, rows in results.items():
        good = Counter(r["kind"] for r in rows if r["ok"])
        seconds = sum(r["seconds"] for r in rows) / len(rows)
        print(f"{model.split('/')[-1]:19} {good['easy']:6} {good['medium']:8} "
              f"{good['hard']:6} {sum(good.values()):5} {seconds:14.1f} "
              f"{sum(r['tokens'] for r in rows):16,}")
