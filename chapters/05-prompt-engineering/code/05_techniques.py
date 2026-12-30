"""Zero-shot, few-shot and step-by-step on the same 40 tickets: accuracy vs cost."""

from evalkit import STRUCTURED, evaluate, load, messages

EXAMPLES = load("examples")  # six labelled tickets that are NOT in the eval set
STEP_BY_STEP = STRUCTURED.replace(
    "Reply with JSON only, no other text:",
    "First explain your reasoning in two or three sentences. "
    "Then give the JSON on the last line:",
)

evaluate(lambda t: messages(STRUCTURED, t), label="zero-shot")
evaluate(lambda t: messages(STRUCTURED, t, EXAMPLES), label="few-shot (6)")
evaluate(lambda t: messages(STEP_BY_STEP, t), label="step-by-step")
evaluate(lambda t: messages(STEP_BY_STEP, t, EXAMPLES), label="few + steps")
