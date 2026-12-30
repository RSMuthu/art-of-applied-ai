# 08. Model Selection and Evaluation

## Set up

`ollama pull llama3.1:8b`, `ollama pull nomic-embed-text`, `ollama pull mistral` and `ollama pull nemotron-3-nano:30b`. The snippets that compare models use all of them.

Run the snippets from this folder:

```bash
cd chapters/08-model-selection-and-evaluation
uv run code/01_bakeoff.py
```

## Snippets

Each `code/NN_name.out.txt` holds the output of a real run.

| File | What it does |
|---|---|
| [`01_bakeoff.py`](code/01_bakeoff.py) | One eval set, three local models: who is good enough, and how fast? |
| [`02_how_many.py`](code/02_how_many.py) | Model A gets 24 of 30 right and model B 26. Is B better? |
| [`03_judge.py`](code/03_judge.py) | An LLM as a judge, and five tests that show how far you can trust it. |
| [`04_frontier.py`](code/04_frontier.py) | Which models are worth a look? Those that no other model beats on everything. |
| [`05_router.py`](code/05_router.py) | Send each request to a small model first, or to the large one, by its kind. |
| [`06_gate.py`](code/06_gate.py) | A shorter prompt saves tokens. What did it break? Compare case by case. |
| [`07_leak.py`](code/07_leak.py) | The prompt's examples come from the eval set. How good does it look? |
| [`08_moved_tag.py`](code/08_moved_tag.py) | You changed nothing, and the score drops: the name points at another model. |
| [`cases.py`](code/cases.py) | Thirty cases from an invoicing assistant: ten easy, ten medium, ten hard. |

## Project

[`model-bakeoff`](project/README.md)
