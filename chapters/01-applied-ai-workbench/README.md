# 01. The Applied AI Workbench

## Set up

`ollama pull llama3.1:8b`. `04_swap_model.py` also asks the large model (`ollama pull llama3.3`, 42 GB). Without it, that line reports `NotFoundError` and the rest still runs. `11_buffered_stream.py` needs nginx.

Run the snippets from this folder:

```bash
cd chapters/01-applied-ai-workbench
uv run code/01_raw_call.py
```

## Snippets

Each `code/NN_name.out.txt` holds the output of a real run.

| File | What it does |
|---|---|
| [`01_raw_call.py`](code/01_raw_call.py) | Call the model server with plain HTTP. No AI library is involved. |
| [`02_window_memory.py`](code/02_window_memory.py) | Load the same model with four context windows and see how much memory each takes. |
| [`03_gateway.py`](code/03_gateway.py) | One call, two providers: print the request LiteLLM would send to each. No network. |
| [`04_swap_model.py`](code/04_swap_model.py) | Ask two models, and one that doesn't exist, for a number Python can work out. |
| [`05_stream.py`](code/05_stream.py) | The same answer twice: once in one piece, once as it is written. |
| [`06_endpoint.py`](code/06_endpoint.py) | The smallest model endpoint worth shipping: it streams, and it has limits. |
| [`07_limits.py`](code/07_limits.py) | Limits on one call, and what each one does when it is reached. |
| [`08_meter.py`](code/08_meter.py) | Wrap every call in a meter that logs tokens, seconds and what a hosted call costs. |
| [`09_cold_start.py`](code/09_cold_start.py) | Production problem 1: the first request after a quiet spell is the slow one. |
| [`10_lost_context.py`](code/10_lost_context.py) | Production problem 2: a prompt longer than the window loses text without an error. |
| [`11_buffered_stream.py`](code/11_buffered_stream.py) | Production problem 3: a stream that arrives all at once behind nginx. |
| [`12_moved_tag.py`](code/12_moved_tag.py) | Production problem 4: a model tag is a name, and a name can be moved. |

## Project

[`hello-llm`](project/README.md)
