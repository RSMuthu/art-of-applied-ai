"""Scores for the search and for the answers: uv run python -m policy_qa.eval"""

import json
from pathlib import Path

from policy_qa.core import Index, answer, rerank

CASES = [json.loads(line) for line in
         Path(__file__).with_name("cases.jsonl").read_text().splitlines()]
TODAY = "2026-06-01"


def score(index, cases):
    """`source` is the right page, `fact` a word of the answer. Both can be null."""
    totals = {"on the shortlist": 0, "among the best 4": 0, "right answer": 0,
              "right source": 0}
    refused, failed = 0, []
    asked = [c for c in cases if c["fact"]]
    for case in cases:
        groups = set(case.get("groups", ["all"]))
        reply = answer(index, case["question"], groups, today=TODAY)
        if not case["fact"]:
            refused += reply["source"] is None
            if reply["source"]:
                failed.append((case["question"], reply["answer"]))
            continue
        short = index.search(case["question"], groups, TODAY)
        best = rerank(case["question"], short)[:4]
        totals["on the shortlist"] += case["source"] in [c["source"] for c in short]
        totals["among the best 4"] += case["source"] in [c["source"] for c in best]
        good = case["fact"].lower() in f"{reply['answer']} {reply['quote']}".lower()
        totals["right answer"] += good
        totals["right source"] += reply["source"] == case["source"]
        if not good:
            failed.append((case["question"], reply.get("rejected") or reply["answer"]))
    return {**{k: f"{v} of {len(asked)}" for k, v in totals.items()},
            "no answer where there is none": f"{refused} of {len(cases) - len(asked)}",
            "failed": failed}


if __name__ == "__main__":
    result = score(Index(), CASES)
    failed = result.pop("failed")
    for name, value in result.items():
        print(f"{name:30} {value}")
    for question, text in failed:
        print(f"  {question}\n    {text}")
