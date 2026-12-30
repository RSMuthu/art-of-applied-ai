"""How small may a picture get, until the model reads something that isn't there?"""

import time
from importlib import import_module

from pages import screenshot, see

QUESTIONS = import_module("05_read_a_screen").QUESTIONS[:6]

if __name__ == "__main__":
    big = screenshot().image
    see(big, "Reply with OK.", 5)  # so the model is loaded before we take the time
    print("width   tokens   right   seconds for each   what it read wrong")
    for width in (2240, 1120, 840, 560, 420, 280):
        small = big.resize((width, width * big.height // big.width))
        start, wrong = time.perf_counter(), []
        for question, right in QUESTIONS:
            reply = see(small, question, 30)
            said = (reply.choices[0].message.content or "nothing").strip()
            if right.lower() not in said.lower():
                wrong.append(f"{right} -> {said[:30]}")
        seconds = (time.perf_counter() - start) / len(QUESTIONS)
        print(f"{width:5} {reply.usage.prompt_tokens:8,} "
              f"{len(QUESTIONS) - len(wrong):3} of {len(QUESTIONS)} "
              f"{seconds:14.1f}      {'; '.join(wrong[:2])}", flush=True)
