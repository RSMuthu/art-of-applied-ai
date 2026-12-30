# 24. Agentic AI Architecture

## Set up

`ollama pull llama3.1:8b` for one snippet. The others run without a model.

Run the snippets from this folder:

```bash
cd chapters/24-agentic-ai-architecture
uv run code/01_constraints.py
```

## Snippets

Each `code/NN_name.out.txt` holds the output of a real run.

| File | What it does |
|---|---|
| [`01_constraints.py`](code/01_constraints.py) | First the walls, then the furniture. What's left when all rules are applied? |
| [`02_same_job.py`](code/02_same_job.py) | Twelve mails to a shop. A workflow and an agent do the same job. |
| [`03_bill.py`](code/03_bill.py) | From mails per day to a monthly bill, and to the number that moves it most. |
| [`04_waiting.py`](code/04_waiting.py) | A server with eight seats. When does the line in front of it get long? |
| [`05_rent_or_call.py`](code/05_rent_or_call.py) | An API costs per token, a GPU costs per hour. Where do the two lines cross? |
| [`06_decisions.py`](code/06_decisions.py) | Reads the decision records of a project, and finds the ones that won't help you. |
| [`07_is_it_worse.py`](code/07_is_it_worse.py) | "The AI is worse than last month." Can we say yes or no? |
| [`08_outage.py`](code/08_outage.py) | The model is away for ten minutes, and 600 mails come in. Four plans. |
| [`09_who_uses_it.py`](code/09_who_uses_it.py) | A platform team lists what it has built. Who uses it? |
| [`10_side_doors.py`](code/10_side_doors.py) | Which files of chapters 1 to 10 reach a model without using the gateway? |
| [`11_shops.py`](code/11_shops.py) | Forty shops pay the same price. What does each one cost? |

## Project

[`support-platform-design`](project/README.md)
