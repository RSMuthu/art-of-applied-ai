"""Production problem: some replies come back without the JSON.

Validate every reply, then retry once with the error. The cause here is common in
production: a reply cap sized from the average reply, and a prompt that asks for
reasoning first. Long replies are cut off before they reach the JSON.
"""

from evalkit import STRUCTURED, ask, load, messages, parse

STEP_BY_STEP = STRUCTURED.replace(
    "Reply with JSON only, no other text:",
    "First explain your reasoning in two or three sentences. "
    "Then give the JSON on the last line:",
)
FIX = ('Your reply did not end with valid JSON using an allowed category and urgency. '
       'Reply with the JSON object only, e.g. {"category": "bug", "urgency": "low"}.')
# Step-by-step replies averaged 68 tokens in 05_techniques.py, so 80 looked safe.
CAP = 80

broken = fixed = calls = 0
for t in load():
    msgs = messages(STEP_BY_STEP, t["text"])
    # Production settings often run warmer than temperature 0.
    reply, usage, _ = ask(msgs, temperature=1.0, max_tokens=CAP)
    calls += 1
    if parse(reply):
        continue
    broken += 1
    print(
        f"{t['id']} stopped at {usage.completion_tokens} tokens: "
        f"...{reply.strip()[-60:]!r}"
    )
    turns = [{"role": "assistant", "content": reply}, {"role": "user", "content": FIX}]
    retry, _, _ = ask(msgs + turns, max_tokens=CAP)
    calls += 1
    fixed += bool(parse(retry))

print(
    f"\n{broken}/40 replies had no usable JSON; the retry fixed {fixed}. "
    f"Calls made: {calls}."
)
