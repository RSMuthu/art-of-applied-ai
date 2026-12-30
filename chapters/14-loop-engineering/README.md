# 14. Loop Engineering

## Set up

`uv sync --group agents` and `ollama pull llama3.1:8b`.

Run the snippets from this folder:

```bash
cd chapters/14-loop-engineering
uv run code/01_the_loop.py
```

## Snippets

Each `code/NN_name.out.txt` holds the output of a real run.

| File | What it does |
|---|---|
| [`01_the_loop.py`](code/01_the_loop.py) | Think, act, look, and again. The whole loop, on one broken function. |
| [`02_stop.py`](code/02_stop.py) | Five loops and five reasons to stop. The model is a stand-in, so it costs nothing. |
| [`03_verify.py`](code/03_verify.py) | Three ways to repair twelve functions: once, with a second look, and with checks. |
| [`04_progress.py`](code/04_progress.py) | Twelve repairs in one long conversation, or each with a fresh start and a file. |
| [`05_schedule.py`](code/05_schedule.py) | Two workers, three jobs on a timer, and a worker that dies in the middle of one. |
| [`06_ask.py`](code/06_ask.py) | Who decides about a refund: the model, a person, or a person only sometimes? |
| [`07_improve.py`](code/07_improve.py) | The outer loop: the failures write the next prompt, and the exam decides about it. |
| [`08_swings.py`](code/08_swings.py) | It repairs A and breaks B, then repairs B and breaks A. Who notices? |
| [`09_deleted_tests.py`](code/09_deleted_tests.py) | All tests are green, because there are no tests any more. |
| [`10_growing.py`](code/10_growing.py) | The same loop twice. One keeps every failed attempt in the conversation. |
| [`11_two_loops.py`](code/11_two_loops.py) | Two loops share twenty jobs and one progress file. How often is each job done? |
| [`broken.py`](code/broken.py) | Twelve small functions from a bike shop. Each has a bug, and checks that show it. |
| [`tickets.py`](code/tickets.py) | Mails to a bike company, and the team that gets them. The teams have their habits. |
| [`workshop.py`](code/workshop.py) | What each loop in this chapter needs: a model, and a judge that runs the code. |

## Project

[`fix-until-green`](project/README.md)
