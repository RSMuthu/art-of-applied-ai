# tiny-gpt

A GPT with 1,024,705 weights that you train on your own machine. It reads Shakespeare's plays one letter at a time, learns to guess the next letter, and prints what it writes along the way, so you can watch words and then lines appear.

- `tiny_gpt/model.py` is the model: an embedding for each letter and each place, five transformer blocks, and one score per letter.
- `tiny_gpt/data.py` downloads the text and cuts it into random stretches of 128 letters.
- `tiny_gpt/train.py` is the training loop, with gradient clipping, a loss on held-back text every 250 steps, and the best checkpoint saved to `data/tiny_gpt.pt`.

It runs on an Nvidia GPU, on Apple Silicon, or on the CPU, and picks the fastest one it finds.

## The data

The text is [Tiny Shakespeare](https://github.com/karpathy/char-rnn/tree/master/data/tinyshakespeare), 1,115,394 characters from the plays, which Andrej Karpathy put into one file for char-rnn. The plays are in the public domain.

The file is not part of this repository. The first run downloads it (1.1 MB) to `data/`, which git ignores, and checks that it's the file the project was tested with. To train on something else, change `load` in `data.py`. Any plain text works, and a megabyte is about the least you want.

## Run it

From the repository root:

```bash
cd chapters/03-neural-networks-and-transformers/project
uv run python -m tiny_gpt.train --steps 1000
```

Leave `--steps` out to train for 5,000 steps. Add `--device cpu` to compare the CPU with your GPU.

## Tests

```bash
uv run pytest chapters/03-neural-networks-and-transformers/project   # offline, a few seconds
```

The tests check that the answer is the text moved on by one letter, that no letter can see what comes after it, and that a small model learns a short text by heart.
