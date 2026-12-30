# 03. Neural Networks and Transformers

## Set up

`uv sync --group torch`. `11_tiny_gpt.py` downloads 1.1 MB of Shakespeare on its first run.

Run the snippets from this folder:

```bash
cd chapters/03-neural-networks-and-transformers
uv run code/01_neuron.py
```

## Snippets

Each `code/NN_name.out.txt` holds the output of a real run.

| File | What it does |
|---|---|
| [`01_neuron.py`](code/01_neuron.py) | One neuron is a weighted vote. It can't say "these two don't match". Three can. |
| [`02_backprop.py`](code/02_backprop.py) | Backpropagation from scratch: every number remembers how it was made. |
| [`03_pytorch_loop.py`](code/03_pytorch_loop.py) | The same gradients from PyTorch, then the four lines that train every model. |
| [`04_bottleneck.py`](code/04_bottleneck.py) | Say a list of digits backwards: from one vector, then looking back at each digit. |
| [`05_attention.py`](code/05_attention.py) | Self-attention from scratch, on four words whose vectors you can read. |
| [`06_block.py`](code/06_block.py) | What turns attention into a transformer block: position, a way around, and a norm. |
| [`07_nan.py`](code/07_nan.py) | Production problem 1: training runs for a while, then the loss turns into NaN. |
| [`08_overfit.py`](code/08_overfit.py) | Production problem 2: training loss falls, and loss on new data goes back up. |
| [`09_seeds.py`](code/09_seeds.py) | Production problem 3: same code, same data, a different result every run. |
| [`10_device.py`](code/10_device.py) | Production problem 4: it runs on the laptop and crashes on the server. |
| [`11_tiny_gpt.py`](code/11_tiny_gpt.py) | The project: train a GPT with a million weights on Shakespeare's plays. |

## Project

[`tiny-gpt`](project/README.md)
