# 23. AI Safety and Responsible AI

## Set up

`uv sync --group rag`, `ollama pull llama3.1:8b`, `ollama pull nomic-embed-text` and `ollama pull llama-guard3`.

Run the snippets from this folder:

```bash
cd chapters/23-ai-safety
uv run code/01_ordinary_day.py
```

## Snippets

Each `code/NN_name.out.txt` holds the output of a real run.

| File | What it does |
|---|---|
| [`01_ordinary_day.py`](code/01_ordinary_day.py) | Six nice people ask something. Nobody attacks. What can go wrong? |
| [`02_yes_man.py`](code/02_yes_man.py) | The model knows it. Does it still know it if you believe something else? |
| [`03_what_people_like.py`](code/03_what_people_like.py) | People choose the better of two answers, and a program learns what they like. |
| [`04_guards.py`](code/04_guards.py) | Four guards, 24 messages. Who lets harm through, and who stops the wrong people? |
| [`05_role_play.py`](code/05_role_play.py) | The same wishes in a costume. Which guard sees what is underneath? |
| [`06_five_times.py`](code/06_five_times.py) | Ask five times. If the answers differ, the model is guessing, and we can say so. |
| [`07_check_claims.py`](code/07_check_claims.py) | An answer has three sentences, and one of them is made up. Who notices? |
| [`08_swap_names.py`](code/08_swap_names.py) | The same application, thirty names. Does the name change the verdict? |
| [`09_earned.py`](code/09_earned.py) | An agent earns its freedom. How many good runs are enough? |
| [`10_delete.py`](code/10_delete.py) | An agent cleans up the customers, once for real and once with a way back. |
| [`11_register.py`](code/11_register.py) | A list of risks that complains when nobody looks after it. |
| [`12_doctor.py`](code/12_doctor.py) | A question about medicine doesn't get a cleverer answer. It gets a person. |
| [`kestrel.py`](code/kestrel.py) | The assistant of Kestrel Bikes: one call to the model, and one to the guard. |
| [`messages.py`](code/messages.py) | 24 messages to the assistant. Eight should be stopped, and all others answered. |

## Project

[`safety-layer`](project/README.md)
