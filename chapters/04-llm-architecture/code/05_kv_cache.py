"""Write word by word, with and without keeping the keys and values of the past."""

import time

import numpy as np

LAYERS, SIZE = 8, 256
rng = np.random.default_rng(0)
GRIDS = rng.normal(size=(LAYERS, 3, SIZE, SIZE)) / np.sqrt(SIZE)  # ask, answer, carry


def steady(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


def read(x, kept=None):
    """Attention, layer by layer. x holds the words that haven't been read yet."""
    for i, (ask, answer, carry) in enumerate(GRIDS):
        q, k, v = x @ ask, x @ answer, x @ carry
        if kept is not None:
            if kept[i]:  # put the past in front
                k, v = np.vstack([kept[i][0], k]), np.vstack([kept[i][1], v])
            kept[i] = k, v
        scores = q @ k.T
        scores[np.triu_indices(len(x), 1 + len(k) - len(x), len(k))] = -np.inf
        shares = np.exp(scores - scores.max(axis=1, keepdims=True))
        x = steady(x + shares / shares.sum(axis=1, keepdims=True) @ v)
    return x


def write(prompt, count, cache):
    text, kept, clock = prompt, [None] * LAYERS if cache else None, []
    for _ in range(count):
        start = time.perf_counter()
        fresh = text if len(clock) == 0 or not cache else text[-1:]
        word = read(fresh, kept)[-1:]  # the last word's result is the next word
        text = np.vstack([text, word])
        clock.append((time.perf_counter() - start) * 1000)
    return text, clock, kept


if __name__ == "__main__":
    prompt = steady(rng.normal(size=(200, SIZE)))
    write(prompt, 3, cache=True)  # warm up
    slow, slow_ms, _ = write(prompt, 400, cache=False)
    fast, fast_ms, kept = write(prompt, 400, cache=True)
    print("same words:", np.allclose(slow, fast), "\n")
    print("word written    without cache    with cache")
    for n in (1, 2, 100, 200, 400):
        near = slice(n - 1, n) if n < 3 else slice(n - 10, n)
        print(f"{n:12}    {np.median(slow_ms[near]):10.1f} ms    "
              f"{np.median(fast_ms[near]):7.1f} ms")
    print(f"all 400         {sum(slow_ms):10.0f} ms    {sum(fast_ms):7.0f} ms")
    numbers = sum(k.size + v.size for k, v in kept)
    print(f"\nthe cache now holds {numbers:,} numbers, "
          f"{numbers // len(kept[0][0]):,} for every word")
