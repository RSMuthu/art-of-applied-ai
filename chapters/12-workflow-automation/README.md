# 12. Workflow Automation

## Set up

`uv sync --group workflows` and `ollama pull llama3.1:8b`.

Run the snippets from this folder:

```bash
cd chapters/12-workflow-automation
uv run code/01_five_steps.py
```

## Snippets

Each `code/NN_name.out.txt` holds the output of a real run.

| File | What it does |
|---|---|
| [`01_five_steps.py`](code/01_five_steps.py) | Every step is right 95% of the time. How often is the whole chain right? |
| [`02_chain.py`](code/02_chain.py) | Read an invoice, check it in code, and only then go on. |
| [`03_routing.py`](code/03_routing.py) | One prompt for every kind of mail, or a router and a small prompt for each kind? |
| [`04_vote.py`](code/04_vote.py) | Ask the same thing five times, count the votes, and don't wait five times. |
| [`05_evaluator.py`](code/05_evaluator.py) | One call writes, a check reads it, and the notes go back. Until it's good. |
| [`06_journal.py`](code/06_journal.py) | A workflow that survives a crash, in a few lines: write down every finished step. |
| [`07_langgraph.py`](code/07_langgraph.py) | The same workflow with LangGraph: draw the steps, and let it save after each one. |
| [`08_approval.py`](code/08_approval.py) | Stop the workflow for a person, for as long as it takes, and go on from there. |
| [`09_duplicates.py`](code/09_duplicates.py) | Step 812 of 1,000 fails, and somebody starts the job again. Who gets paid twice? |
| [`10_rate_limit.py`](code/10_rate_limit.py) | A hundred calls at once, and the provider allows eight. What happens to the rest? |
| [`11_waiting.py`](code/11_waiting.py) | An approval waits for three weeks. Give each request a deadline and a deputy. |
| [`llm.py`](code/llm.py) | One helper for all snippets: ask the model, as text or in a form. |
| [`mails.py`](code/mails.py) | Twelve mails to accounts@kestrel-bikes.example, and what's right for each. |

## Project

[`invoice-pipeline`](project/README.md)
