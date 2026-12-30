# 04. LLM Architecture

## Set up

`uv sync --group torch` and `ollama pull llama3.1:8b`. Close your other programs before you measure speed.

Run the snippets from this folder:

```bash
cd chapters/04-llm-architecture
uv run code/01_bpe.py
```

## Snippets

Each `code/NN_name.out.txt` holds the output of a real run.

| File | What it does |
|---|---|
| [`01_bpe.py`](code/01_bpe.py) | A tokenizer from scratch: keep gluing together the pair that occurs most often. |
| [`02_tokens.py`](code/02_tokens.py) | What Llama 3.1 counts: the same sentence in seven languages, and other surprises. |
| [`03_letters.py`](code/03_letters.py) | Count letters in words the model only sees in pieces. |
| [`04_base_or_chat.py`](code/04_base_or_chat.py) | The same model with and without its chat template: it completes, or it answers. |
| [`05_kv_cache.py`](code/05_kv_cache.py) | Write word by word, with and without keeping the keys and values of the past. |
| [`06_prefill_decode.py`](code/06_prefill_decode.py) | Two speeds: reading the prompt, and writing the answer. |
| [`07_sampling.py`](code/07_sampling.py) | Temperature and top-p by hand, on the odds a real model gives for its next token. |
| [`08_context.py`](code/08_context.py) | Text longer than the window: the front disappears, and nobody tells you. |
| [`09_long_table.py`](code/09_long_table.py) | Well below the limit: the same question, with more and more rows to look through. |
| [`10_memory.py`](code/10_memory.py) | How much memory does a model need? Its weights, plus a cache that grows. |
| [`11_quantize.py`](code/11_quantize.py) | Round a model's weights to a few bits, and see what it can still do. |
| [`12_experts.py`](code/12_experts.py) | A mixture of experts: many small networks, and a router that wakes up one of them. |
| [`13_repeats.py`](code/13_repeats.py) | Problem 4: at temperature 0, an autocomplete feature repeats itself forever. |

## Project

[`llm-xray`](project/README.md)
