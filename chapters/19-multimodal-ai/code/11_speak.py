"""How long does a computer need to say something, and when is the first word there?"""

import re
import time

from sound import RATE, kokoro

ANSWER = ("The printer is offline, so your order is waiting. Switch the printer off, "
          "count to ten, and switch it on again. Then press Retry. If that doesn't "
          "help, call Ron in the workshop. Your order isn't lost.")


def sentences(text):
    return re.split(r"(?<=[.!?])\s+", text)


def make(text):
    start = time.perf_counter()
    audio, _ = kokoro().create(text, voice="af_heart", lang="en-us")
    return time.perf_counter() - start, len(audio) / RATE


if __name__ == "__main__":
    make("Hello.")  # the model is loaded now
    needed, long = make(ANSWER)
    print(f"all at once:      {long:.1f} s of speech, ready after {needed:.1f} s, "
          f"{needed / long:.2f} s of work for each second")
    clock = playing_until = first = gaps = 0
    for sentence in sentences(ANSWER):
        needed, long = make(sentence)
        clock += needed  # the next sentence is made while this one is playing
        first = first or clock
        gaps += max(0, clock - playing_until) if playing_until else 0
        playing_until = max(playing_until, clock) + long
    print(f"by the sentence:  the first word after {first:.1f} s, "
          f"and {gaps:.1f} s of gaps between the sentences")
