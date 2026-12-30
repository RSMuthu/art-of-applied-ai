"""Production problem: one prompt, two models. Re-run the eval before any swap."""

import os

from evalkit import STRUCTURED, evaluate, load, messages

EXAMPLES = load("examples")
# With ~45 GB of free memory, add os.getenv("COURSE_MODEL_LARGE") to try a 70B model.
MODELS = [os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b"), "ollama_chat/mistral"]
for model in MODELS:
    label = model.split("/")[1]
    evaluate(lambda t: messages(STRUCTURED, t, EXAMPLES), model=model, label=label)
