"""Whisper on a laptop: what does it hear in a quiet room, in noise, and in silence?"""

import os
import re
import time
from functools import cache

import numpy as np
from faster_whisper import WhisperModel
from scipy.signal import resample_poly
from sound import RATE, speak

EARS = os.getenv("COURSE_WHISPER", "base")
SAID = ("The printer P R 0 8 is offline, and order 2 0 9 3 1 has been waiting "
        "since this morning. Can you tell me who can help me with that?")
RIGHT = SAID.replace("P R", "PR")


@cache
def whisper():
    return WhisperModel(EARS, device="cpu", compute_type="int8", cpu_threads=4)


def hear(audio, **more):
    """Whisper wants 16,000 numbers a second. Gives back parts, with their times."""
    parts, _ = whisper().transcribe(resample_poly(audio, 16_000, RATE).astype("f4"),
                                    language="en", **more)
    return list(parts)


def words(text):
    return re.findall(r"[a-z]+|\d", text.lower())


def mistakes(said, heard):
    """How many words must change, to get from one text to the other?"""
    row = list(range(len(heard) + 1))
    for i, a in enumerate(said, 1):
        old, row[0] = row[0], i
        for j, b in enumerate(heard, 1):
            old, row[j] = row[j], min(old + (a != b), row[j] + 1, row[j - 1] + 1)
    return row[-1]


if __name__ == "__main__":
    dice = np.random.default_rng(7)
    audio = speak(SAID, "bm_george")
    hear(audio)  # the model is loaded now
    start = time.perf_counter()
    for part in hear(audio):
        print(f"{part.start:5.1f} s to {part.end:4.1f} s {part.text}")
    needed, long = time.perf_counter() - start, len(audio) / RATE
    print(f"{long:.1f} s of speech, written down in {needed:.1f} s\n")
    voice = np.sqrt((audio**2).mean())
    for name, share in (("quiet", 0), ("a fan", 0.1), ("a workshop", 0.5),
                        ("as loud as the voice", 1), ("twice as loud", 2)):
        noisy = audio + dice.normal(0, voice * share, len(audio)).astype("f4")
        text = " ".join(part.text.strip() for part in hear(noisy))
        wrong = mistakes(words(RIGHT), words(text))
        print(f"{name:21} {wrong:2} of {len(words(RIGHT))} words wrong   {text[:50]}")
    print("\nand when nobody says anything?")
    for name, noise in (("silence", 0), ("a fan", 0.01), ("a workshop", 0.05)):
        nobody = dice.normal(0, noise, 5 * RATE)
        text = " ".join(part.text.strip() for part in hear(nobody))
        safe = " ".join(part.text.strip() for part in hear(nobody, vad_filter=True))
        print(f"{name:12} {(text or '(nothing)')[:36]:38} "
              f"with a check for speech: {safe or '(nothing)'}")
