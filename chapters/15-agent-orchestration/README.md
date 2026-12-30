# 15. Agent Orchestration

## Set up

`uv sync --group orchestration --group workflows` and `ollama pull llama3.1:8b`.

Run the snippets from this folder:

```bash
cd chapters/15-agent-orchestration
uv run code/01_one_call.py
```

## Snippets

Each `code/NN_name.out.txt` holds the output of a real run.

| File | What it does |
|---|---|
| [`01_one_call.py`](code/01_one_call.py) | Eight listings in one context, or a fresh context for each. Who reads better? |
| [`02_organiser.py`](code/02_organiser.py) | An organiser by hand: a plan, a fresh reader for each house, and notes on disk. |
| [`03_one_is_missing.py`](code/03_one_is_missing.py) | Eight readers at the same time, and one of them never comes back. |
| [`04_what_it_sends.py`](code/04_what_it_sends.py) | What does a deep agent put into the first prompt, before you've said a word? |
| [`05_orders.py`](code/05_orders.py) | The boss (main agent) sends a reader (subagent) into the listings. We watch both. |
| [`06_good_form.py`](code/06_good_form.py) | Same reader, same eight listings. Only the order that it gets is different. |
| [`07_checkpoints.py`](code/07_checkpoints.py) | An agent dies in the middle. The next one goes on where it stopped. |
| [`08_approval.py`](code/08_approval.py) | The agent wants to pay. A person reads the exact call, and decides. |
| [`09_small_model.py`](code/09_small_model.py) | The same deep agent in four sizes. How much does an 8B model get done? |
| [`10_guest_list.py`](code/10_guest_list.py) | The prompt says that nothing may be changed. The connection says it, too. |
| [`11_telephone.py`](code/11_telephone.py) | Five model calls rewrite a message. Does it still say what Ines wanted to know? |
| [`12_lost_findings.py`](code/12_lost_findings.py) | Four readers answer a question and are gone. Then comes a second question. |
| [`13_unused_todo.py`](code/13_unused_todo.py) | An agent has a tool for a todo list. Does the small model use it? |
| [`trip.py`](code/trip.py) | What the snippets in this chapter share: a model, eight houses, and our wishes. |

## Project

[`research-desk`](project/README.md)
