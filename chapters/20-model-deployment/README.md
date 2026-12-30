# 20. Model Deployment and Inference Optimization

## Set up

`ollama pull llama3.1:8b` and `ollama pull nomic-embed-text`. `05_bits.py` needs a Mac with Apple's chip and `uv sync --group finetuning`, and downloads Qwen2.5-1.5B-Instruct (3.1 GB) on the first run. The project also runs in Docker.

Run the snippets from this folder:

```bash
cd chapters/20-model-deployment
uv run code/01_speed_limit.py
```

## Snippets

Each `code/NN_name.out.txt` holds the output of a real run.

| File | What it does |
|---|---|
| [`01_speed_limit.py`](code/01_speed_limit.py) | How fast can a model write, and what does that cost? The memory decides it. |
| [`02_seats.py`](code/02_seats.py) | Eight people ask at the same moment. Does it help to answer them together? |
| [`03_free_seats.py`](code/03_free_seats.py) | A bus or a chairlift? Two ways to fill the seats of a GPU. |
| [`04_pages.py`](code/04_pages.py) | How many people fit into the memory of one GPU, next to the model? |
| [`05_bits.py`](code/05_bits.py) | One small model with 16, 8, 6, 4, 3 and 2 bits. What can it still do? |
| [`06_same_question.py`](code/06_same_question.py) | Two questions look alike. May the second one get the answer to the first? |
| [`07_rush_hour.py`](code/07_rush_hour.py) | Monday, 8:30, and everybody asks something. When is the second GPU there? |
| [`08_long_and_short.py`](code/08_long_and_short.py) | One long document, and everybody else has to wait. Unless we cut it into pieces. |
| [`09_first_word.py`](code/09_first_word.py) | When is the first word there, and when is the last one? Two different clocks. |

## Project

[`ai-gateway`](project/README.md)
