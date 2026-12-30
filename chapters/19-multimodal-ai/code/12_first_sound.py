"""You ask something out loud. How long is it quiet, and where does the time go?"""

import os
import re
import time
from importlib import import_module

from pages import litellm
from sound import kokoro, speak

hear = import_module("09_whisper").hear
MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
QUESTION = "The printer P R 0 8 is offline. What should I do now?"
FACTS = """Help the people of a bike company in four short sentences, without a list.
A printer that is offline: switch it off, wait ten seconds, switch it on, press Retry.
Orders are never lost, they wait. If that doesn't help, Ron in the workshop does."""
PATIENCE = 0.9  # seconds of silence until we know that they're finished, see 10


def stream(question):
    local = {"num_ctx": 8192} if MODEL.startswith("ollama") else {}
    for part in litellm.completion(
            model=MODEL, temperature=0, max_tokens=150, timeout=300, stream=True,
            messages=[{"role": "system", "content": FACTS},
                      {"role": "user", "content": question}], **local):
        yield part.choices[0].delta.content or ""


def first_sound(audio, wait_for_all):
    """Seconds for each step, until something comes out of the loudspeaker."""
    clock, text = [time.perf_counter()], ""
    question = " ".join(part.text.strip() for part in hear(audio))
    clock.append(time.perf_counter())
    for piece in stream(question):
        text += piece
        first = re.match(r"\s*(.+?[.!?])\s", text)
        if first and not wait_for_all:
            text = first[1]
            break
    clock.append(time.perf_counter())
    kokoro().create(text, voice="af_heart", lang="en-us")
    clock.append(time.perf_counter())
    return [b - a for a, b in zip(clock, clock[1:])]


if __name__ == "__main__":
    audio = speak(QUESTION, "bm_george")
    first_sound(audio, False)  # now all three models are loaded
    print(" " * 18 + " finished?   hearing  thinking  speaking  first sound")
    for name, seconds in (("everything first", first_sound(audio, True)),
                          ("by the sentence", first_sound(audio, False)),
                          ("a ready sentence", [0, 0, 0])):  # made yesterday
        steps = [PATIENCE, *seconds]
        shown = [f"{s:.1f} s" if s else "-" for s in (*steps, sum(steps))]
        print(f"{name:18}" + "".join(f"{s:>10}" for s in shown))
