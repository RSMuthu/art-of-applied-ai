"""How many people fit into the memory of one GPU, next to the model?"""

import random

GPU, MODEL = 24.0, 4.9  # gigabytes: a small card, and Llama 3.1 8B with 4 bits
PER_TOKEN = 2 * 32 * 8 * 128 * 2 / 1e9  # keys and values, layers, heads, size, bytes
LIMIT = 8192  # the longest chat that we allow
PAGE = 16  # tokens


def chats(count=1000, seed=20):
    """Tokens in each chat. Most are short, and a few are very long."""
    dice = random.Random(seed)
    return [min(LIMIT, int(dice.lognormvariate(6.9, 0.8))) for _ in range(count)]


def fits(lengths, room, size_of):
    """How many of them can sit down, one after the other, until the room is full."""
    used = 0
    for count, length in enumerate(lengths):
        used += size_of(length) * PER_TOKEN
        if used > room:
            return count
    return len(lengths)


if __name__ == "__main__":
    lengths, room = chats(), GPU - MODEL
    print(f"{room:.1f} GB are free. One token needs {PER_TOKEN * 1e6:.0f} KB, and the "
          f"longest chat {LIMIT * PER_TOKEN:.1f} GB")
    print(f"a chat has {sorted(lengths)[500]:,} tokens in the middle, "
          f"and {sorted(lengths)[950]:,} or more in 1 of 20\n")
    whole = fits(lengths, room, lambda n: LIMIT)
    pages = fits(lengths, room, lambda n: -(-n // PAGE) * PAGE)
    share = sum(lengths[:whole]) / (whole * LIMIT)
    print(f"a room of {LIMIT:,} tokens for each:  {whole:3} people, "
          f"and {share:.0%} of the memory is really used")
    print(f"pages of {PAGE} tokens, as needed:  {pages:3} people")
    print("\nand if all of them keep talking?")
    print("                  now         twice as long  four times as long")
    for people in (20, 40, 60, 80, 100):
        need = [sum(min(LIMIT, n * more) for n in lengths[:people]) * PER_TOKEN
                for more in (1, 2, 4)]
        print(f"  {people:3} people " + "".join(
            f"{gb:7.1f} GB{'  full!' if gb > room else '       '}" for gb in need))
