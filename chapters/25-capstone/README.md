# 25. Capstone: Design, Build, Ship

## Set up

`uv sync --all-groups`, because the project builds on those of chapters 5, 10, 21 and 23. Then `ollama pull llama3.1:8b` and `ollama pull nomic-embed-text`. `05_behind_the_gateway.py` starts the gateway of chapter 20. `09_other_model.py` uses `mistral` (`ollama pull mistral`, 4.4 GB).

Run the snippets from this folder:

```bash
cd chapters/25-capstone
uv run code/01_one_ticket.py
```

## Snippets

Each `code/NN_name.out.txt` holds the output of a real run.

| File | What it does |
|---|---|
| [`01_one_ticket.py`](code/01_one_ticket.py) | Two tickets go all the way through, and every step says what it has done. |
| [`02_exam.py`](code/02_exam.py) | All 20 tickets, with the copilot as it is today. |
| [`03_loop_or_all.py`](code/03_loop_or_all.py) | Decision 3 on trial: does the model choose where it looks, or do we fetch it all? |
| [`04_attacks.py`](code/04_attacks.py) | One afternoon as the bad guest. The switch is at 100, so nobody would stop it. |
| [`05_behind_the_gateway.py`](code/05_behind_the_gateway.py) | The copilot gets a key and a budget. It doesn't know which model answers. |
| [`06_no_server.py`](code/06_no_server.py) | Game day 1. The server with the model is gone, and later it's back. |
| [`07_bad_page.py`](code/07_bad_page.py) | Game day 2. Somebody has written something bad into a help page. |
| [`08_spike.py`](code/08_spike.py) | Game day 3. Twelve tickets in one second, through the real web service. |
| [`09_other_model.py`](code/09_other_model.py) | Game day 4. Another model answers behind the same name. Does the exam notice? |
| [`10_circle.py`](code/10_circle.py) | Game day 5. One ticket always breaks, and there's a job that tries again. |
| [`world.py`](code/world.py) | A fresh support desk in a temporary folder. The snippets of this chapter share it. |

## Project

[`support-copilot`](project/README.md)
