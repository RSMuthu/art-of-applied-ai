"""An automatic prompt optimizer: a model rewrites the prompt, the eval decides.

Tunes on the first 24 tickets (dev) and reports on the last 16 (test), which the
optimizer never sees. Scored on its own tuning tickets, the winner would look better
than it is.
"""

import os
import re

from evalkit import STRUCTURED, ask, evaluate, load, messages

PROPOSER = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
dev, test = load()[:24], load()[24:]

REWRITE = """You improve prompts for a support-ticket classifier.
Below is the current system prompt and tickets it labelled wrongly.
Rewrite the system prompt so tickets like these get the right labels.
Sharpen the definitions; do not quote or mention these specific tickets.
Keep the same categories, the same urgencies and the same JSON reply format.
Return only the new system prompt between <prompt> and </prompt>.

<current_prompt>
{prompt}
</current_prompt>

<failures>
{failures}
</failures>"""


def failures(run):
    return "\n".join(
        f"- ticket: {r['text']}\n"
        f"  correct: {r['want']['category']}/{r['want']['urgency']}  "
        f"labelled: {r['got'].get('category')}/{r['got'].get('urgency')}"
        for r in run["rows"] if not (r["category"] and r["urgency"])
    )


best = STRUCTURED
best_run = evaluate(lambda t: messages(best, t), dev, label="start (dev)")
for rnd in range(1, 4):
    request = REWRITE.format(prompt=best, failures=failures(best_run))
    reply, _, _ = ask([{"role": "user", "content": request}], PROPOSER, temperature=0.7)
    found = re.search(r"<prompt>(.*?)</prompt>", reply, re.S)
    if not found:
        print(f"round {rnd}: no <prompt> in the reply, skipped")
        continue
    candidate = found[1].strip()
    run = evaluate(lambda t: messages(candidate, t), dev, label=f"round {rnd} (dev)")
    if run["both"] > best_run["both"]:
        best, best_run = candidate, run
        print("  kept")
    else:
        print("  discarded")

print(f"\nBest prompt ({len(best)} characters):\n{best}\n")
print("Held-out test set, never shown to the optimizer:")
evaluate(lambda t: messages(STRUCTURED, t), test, label="original (test)")
evaluate(lambda t: messages(best, t), test, label="optimized (test)")
