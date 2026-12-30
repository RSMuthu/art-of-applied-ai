"""How a picture becomes tokens, and what they cost."""

from math import ceil

import numpy as np
from pages import screenshot

SIDE, EDGE, MOST = 28, 2576, 4784  # Claude Opus 5.6, docs of December 2026
DOLLARS = 4  # for a million input tokens


def patches(image, side=SIDE):
    """Cuts the picture into squares. Each square is one long row of numbers."""
    pixels = np.asarray(image) / 255
    high, wide = (n // side for n in pixels.shape[:2])
    cut = pixels[:high * side, :wide * side].reshape(high, side, wide, side, 3)
    return cut.swapaxes(1, 2).reshape(high * wide, side * side * 3)


def tokens(width, height):
    """One token for each square. Pictures over the limit are made smaller first."""
    scale = min(1, EDGE / max(width, height))
    while True:
        count = ceil(int(width * scale) / SIDE) * ceil(int(height * scale) / SIDE)
        if count <= MOST:
            return count
        scale *= 0.999


if __name__ == "__main__":
    squares = patches(screenshot().image)
    print(f"a screenshot of 1120 x 700: {len(squares)} squares, "
          f"{squares.shape[1]:,} numbers in each")
    print(f"{(squares.min(axis=1) == 1).mean():.0%} of the squares are empty paper\n")
    print("picture                          tokens   10,000 of them")
    for name, width, height in [
            ("a stamp", 200, 200), ("our screenshot", 1120, 700),
            ("a laptop screen", 1920, 1080), ("a 4K screen", 3840, 2160),
            ("a photo from a phone", 4032, 3024)]:
        count = tokens(width, height)
        print(f"{name:21} {width:4} x {height:4} {count:6,} "
              f"{count * 10_000 * DOLLARS / 1e6:12,.0f} $")
