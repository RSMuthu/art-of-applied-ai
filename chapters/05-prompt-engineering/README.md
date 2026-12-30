# 05. Prompt Engineering, Optimization and Compression

## Set up

`ollama pull llama3.1:8b`. `10_model_swap.py` compares it with `mistral` (`ollama pull mistral`, 4.4 GB).

Run the snippets from this folder:

```bash
cd chapters/05-prompt-engineering
uv run code/01_first_call.py
```

## Snippets

Each `code/NN_name.out.txt` holds the output of a real run.

| File | What it does |
|---|---|
| [`01_first_call.py`](code/01_first_call.py) | One call to a local model, with the meter running: tokens in, tokens out, seconds. |
| [`02_chat_template.py`](code/02_chat_template.py) | The string the model actually reads. |
| [`03_anatomy.py`](code/03_anatomy.py) | A one-line prompt against the six-part prompt, on four tickets; read the replies. |
| [`04_baseline.py`](code/04_baseline.py) | Score the structured prompt on all 40 labelled tickets: the baseline number. |
| [`05_techniques.py`](code/05_techniques.py) | Zero-shot, few-shot and step-by-step on the same 40 tickets: accuracy vs cost. |
| [`06_optimize.py`](code/06_optimize.py) | An automatic prompt optimizer: a model rewrites the prompt, the eval decides. |
| [`07_compress.py`](code/07_compress.py) | Compression: fewer prompt tokens, same accuracy. The eval decides what can go. |
| [`08_prefix_cache.py`](code/08_prefix_cache.py) | Prefix caching: the same prompt is cheaper the second time, unless its start changes. |
| [`09_injection.py`](code/09_injection.py) | Prompt injection: instructions hidden in a ticket. |
| [`10_model_swap.py`](code/10_model_swap.py) | Production problem: one prompt, two models. Re-run the eval before any swap. |
| [`11_format_retry.py`](code/11_format_retry.py) | Production problem: some replies come back without the JSON. |
| [`12_find_prompts.py`](code/12_find_prompts.py) | Production problem: nobody knows which prompt is running. |
| [`evalkit.py`](code/evalkit.py) | The triage prompt and a tiny eval harness, shared by the numbered snippets. |

## Project

[`ticket-triage`](project/README.md)
