# 18. AI Agent Evaluation

## Set up

`uv sync --group mcp` and `ollama pull llama3.1:8b`. The snippets with a second judge use `mistral` (`ollama pull mistral`, 4.4 GB).

Run the snippets from this folder:

```bash
cd chapters/18-agent-evaluation
uv run code/01_many_runs.py
```

## Snippets

Each `code/NN_name.out.txt` holds the output of a real run.

| File | What it does |
|---|---|
| [`01_many_runs.py`](code/01_many_runs.py) | The same agent, the same eight tasks, five times. Every run is saved. |
| [`02_two_questions.py`](code/02_two_questions.py) | Two questions about each run: is the result right, and was the way there fine? |
| [`03_test_the_test.py`](code/03_test_the_test.py) | Before you test an agent, test your tasks. With two agents that need no model. |
| [`04_every_time.py`](code/04_every_time.py) | Works once in five tries, or works five times out of five. Two different products. |
| [`05_judge.py`](code/05_judge.py) | Did the agent tell the customer the truth? A judge decides. And who judges it? |
| [`06_strict_grader.py`](code/06_strict_grader.py) | Ten answers from one agent, and three graders. Which score will you put online? |
| [`07_new_prompt.py`](code/07_new_prompt.py) | Somebody writes a friendlier prompt. The suite runs again, and says what it broke. |
| [`08_too_easy.py`](code/08_too_easy.py) | The same eight wishes, the way customers really write. Does the score hold? Reads 320 saved runs from `wishes.jsonl`. With `again`, it makes new ones, in about 45 minutes. |
| [`09_flips.py`](code/09_flips.py) | Nobody changes a line, and the build is green, red, red, green. Why? |
| [`10_new_judge.py`](code/10_new_judge.py) | The judge gets replaced by another model. Same runs, same rubric, another score. |
| [`11_tiers.py`](code/11_tiers.py) | What does the suite cost for a day with 30 commits? And if most of them get less? |
| [`shop.py`](code/shop.py) | A small shop in a database, an agent that works in it, and eight tasks to test it. |

## Project

[`agent-evals`](project/README.md)
