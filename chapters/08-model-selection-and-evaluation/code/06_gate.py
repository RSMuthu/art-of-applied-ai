"""A shorter prompt saves tokens. What did it break? Compare case by case."""

import json
import os
import sys
from pathlib import Path

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from cases import CASES, right  # noqa: E402

MODEL = "ollama_chat/llama3.1:8b"
CHANGE = "\n\nReply with the result only, no explanation."
ALLOWED = 1  # one flip can be noise, and somebody still has to look at it


def answer(prompt):
    reply = litellm.completion(
        model=MODEL, temperature=0, max_tokens=1500, timeout=300, num_ctx=2048,
        messages=[{"role": "user", "content": prompt}])
    return reply.choices[0].message.content, reply.usage.completion_tokens


def compare(before, after):
    """Which cases got better, and which got worse?"""
    pairs = list(enumerate(zip(before, after)))
    return ([i for i, (b, a) in pairs if a and not b],
            [i for i, (b, a) in pairs if b and not a])


if __name__ == "__main__":
    baseline = json.loads(Path(__file__).with_name("results.json").read_text())[MODEL]
    new = [answer(case["prompt"] + CHANGE) for case in CASES]
    before = [row["ok"] for row in baseline]
    after = [right(case, text) for case, (text, _) in zip(CASES, new)]
    fixed, broken = compare(before, after)
    print(f"before: {sum(before)} of {len(CASES)}, "
          f"{sum(r['tokens'] for r in baseline):,} tokens written")
    print(f"after:  {sum(after)} of {len(CASES)}, {sum(t for _, t in new):,} tokens")
    print(f"fixed {len(fixed)}, broke {len(broken)}")
    for i in broken[:3]:
        print(f"  {CASES[i]['kind']}: {CASES[i]['text'][:75]}")
        print(f"    says {new[i][0].strip()[:40]!r}, right is {CASES[i]['answer']!r}")
    print("GATE:", "blocked" if len(broken) > ALLOWED else "ok")
