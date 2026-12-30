"""When has somebody finished speaking? Loudness and a little patience."""

import numpy as np
from sound import RATE, speak

STEP = RATE // 50  # we look every 20 ms


def loud(audio):
    """Loudness of each 20 ms, in decibels."""
    parts = audio[:len(audio) // STEP * STEP].reshape(-1, STEP)
    return 20 * np.log10(np.sqrt((parts**2).mean(axis=1)) + 1e-6)


def end_of_speech(audio, patience, line=-40):
    """The second at which we answer: somebody spoke, and then it was quiet enough."""
    quiet, started = 0, False
    for i, level in enumerate(loud(audio)):
        started = started or level > line
        quiet = 0 if level > line else quiet + 1
        if started and quiet * STEP / RATE >= patience:
            return (i + 1) * STEP / RATE
    return None


def room(audio, noise, seed=7):
    return audio + np.random.default_rng(seed).normal(0, noise, len(audio))


if __name__ == "__main__":
    pause, after = np.zeros(int(0.7 * RATE)), np.zeros(3 * RATE)
    first = speak("My screen says, error E, four, one, one,")
    talk = np.concatenate([first, pause, speak("seven."), after])
    done = (len(talk) - len(after)) / RATE
    print(f"somebody speaks for {done:.1f} s, with a pause of 0.7 s to think\n")
    print("patience   we answer after")
    for patience in (0.3, 0.5, 0.9, 1.5):
        at = end_of_speech(talk, patience)
        print(f"{patience:6.1f} s {at:12.1f} s   " + (
            "we interrupt them" if at < done else f"{at - done:.1f} s of silence"))
    print("\nand in a workshop with a machine running?")
    noisy = room(talk, 0.02)
    print(f"  the line at -40 dB:  {end_of_speech(noisy, 0.9) or 'we never answer'}")
    floor = np.percentile(loud(noisy), 10)  # the quietest moments are the room itself
    for above in (3, 6, 10):
        at = end_of_speech(noisy, 0.9, floor + above)
        what = "we never answer" if not at else f"we answer after {at:.1f} s" + (
            ", and interrupt them" if at < done else "")
        print(f"  {above:2} dB over the room:  {what}")
