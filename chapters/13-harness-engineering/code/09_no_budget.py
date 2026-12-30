"""An agent that never finishes, with and without a budget. No model needed."""

import sys
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace as Box

sys.path.insert(0, str(Path(__file__).parent))
harness = import_module("02_harness")


def stubborn(messages, **_):
    """Stands in for a model that reads the same missing file again and again."""
    call = Box(id="1", function=Box(name="read_file", arguments='{"path": "q3.md"}'))
    message = Box(content="", tool_calls=[call], model_dump=lambda **_: {
        "role": "assistant", "content": "", "tool_calls": []})
    words = sum(len(m["content"]) for m in messages) // 4  # about 4 letters per token
    return Box(choices=[Box(message=message)], usage=Box(total_tokens=400 + words))


def read_file(path: str) -> str:
    """Read a text file."""
    raise FileNotFoundError("There's no file q3.md. In that folder are: q1.md, q2.md, "
                            "q4.md, notes.md")


if __name__ == "__main__":
    harness.litellm.completion = stubborn
    print("limits                        steps      tokens")
    for name, limits in (
            ("one night, no limits", {"steps": 2_000, "tokens": 10**12}),
            ("30,000 tokens", {"steps": 2_000, "tokens": 30_000}),
            ("30,000 tokens and 8 steps", {})):
        text, trace = harness.agent("Sum up the third quarter.",
                                    {"read_file": read_file}, **limits)
        print(f"{name:26} {trace[-1]['step']:8,} {trace[-1]['tokens']:11,}   {text}")
