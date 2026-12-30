"""Understands eight questions without any training, as they did in the 1970s."""

import numpy as np
from sound import mel, speak

QUESTIONS = ["What went wrong?", "How do I fix it?", "Who can help me?",
             "Read it to me.", "Which printer is it?", "Is my order lost?",
             "What does the button do?", "Say that again."]
OTHERS = {"am_michael": "a man, US", "bf_emma": "a woman, UK", "bm_george": "a man, UK"}


def steps(audio):
    """The sound as a list of columns. We only keep how it differs from the average."""
    picture = mel(audio)[::3]
    picture = picture[picture.mean(axis=1) > picture.mean() - 1]  # drop the silence
    picture = picture - picture.mean(axis=0)
    return picture / np.linalg.norm(picture, axis=1, keepdims=True)


def distance(a, b):
    """Lays two sounds over each other. One may be slower than the other."""
    above = [0] + [np.inf] * len(b)
    for row in (1 - a @ b.T).tolist():
        here = [np.inf]
        for j, cost in enumerate(row, 1):
            here.append(cost + min(above[j], here[-1], above[j - 1]))
        above = here
    return above[-1] / (len(a) + len(b))


def understand(audio, known, limit=None):
    """The question that sounds most similar, and how far away it is."""
    heard = steps(audio)
    far, best = min((distance(heard, sound), text) for text, sound in known.items())
    return (best if limit is None or far <= limit else None), far


if __name__ == "__main__":
    known = {text: steps(speak(text)) for text in QUESTIONS}  # one woman, once
    print("the same eight questions, from people it has never heard")
    for voice, who in OTHERS.items():
        said = {text: understand(speak(text, voice), known) for text in QUESTIONS}
        good = sum(text == best for text, (best, _) in said.items())
        print(f"  {who:12} {good} of {len(QUESTIONS)}, "
              f"distance {min(f for _, f in said.values()):.2f} to "
              f"{max(f for _, f in said.values()):.2f}")
    print("\nand something that isn't on the list")
    for text in ("Do you have any coffee?", "What's the weather like?"):
        best, far = understand(speak(text, "am_michael"), known)
        print(f"  {text}  ->  {best} ({far:.2f})")
