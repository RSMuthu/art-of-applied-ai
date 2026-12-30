"""A sentence as numbers, and then as a picture. That's what a speech model gets."""

import numpy as np
from sound import RATE, mel, speak

INKS = " .:-=+*#%@"


def draw(picture, wide=78, high=14):
    """Low tones at the bottom, time from left to right."""
    rows = np.array_split(picture.T[::-1], high)
    cells = np.array([[part.mean() for part in np.array_split(row, wide, axis=1)]
                      for row in rows])
    cells = (cells - cells.min()) / (cells.max() - cells.min())
    return "\n".join("".join(INKS[int(c * 9.99)] for c in row) for row in cells)


if __name__ == "__main__":
    audio = speak("The printer is offline.")
    picture = mel(audio)
    print(f"{len(audio) / RATE:.1f} seconds are {len(audio):,} numbers")
    print(f"as a picture: {picture.shape[0]} columns with {picture.shape[1]} "
          "numbers in each\n")
    print(draw(picture))
