# 21. LLMOps

## Set up

`uv sync --group llmops`, `ollama pull llama3.1:8b` and `ollama pull nomic-embed-text`. `04_ask_phoenix.py` needs a running Phoenix with some traces in it. Two snippets use `mistral` as the second model (`ollama pull mistral`, 4.4 GB). Phoenix has the Elastic License 2.0, so you can use it for your own work, but not sell it as a service.

Run the snippets from this folder:

```bash
cd chapters/21-llmops
uv run code/01_version.py
```

## Snippets

Each `code/NN_name.out.txt` holds the output of a real run.

| File | What it does |
|---|---|
| [`01_version.py`](code/01_version.py) | What's running? The name of the model and the git commit don't tell you. |
| [`02_trace.py`](code/02_trace.py) | One ticket, and everything that happened to it. |
| [`03_opentelemetry.py`](code/03_opentelemetry.py) | The same trace with OpenTelemetry, so that any tool can read it. |
| [`04_ask_phoenix.py`](code/04_ask_phoenix.py) | Questions that you can answer once the traces are in one place. |
| [`05_which_step.py`](code/05_which_step.py) | A customer got a bad answer. The trace says which step to repair. |
| [`06_keep.py`](code/06_keep.py) | Keep the numbers for a year, and the words for a month. |
| [`07_gate.py`](code/07_gate.py) | A gate for each change: 40 tickets, but only ask what we don't know yet. |
| [`08_canary.py`](code/08_canary.py) | Show the new version to a few customers first. How many, and for how long? |
| [`09_who_finds_it.py`](code/09_who_finds_it.py) | Which live answers are wrong? A second reader should point at them. |
| [`10_thumbs.py`](code/10_thumbs.py) | If you let the clicks decide, which answer wins? |
| [`11_spend.py`](code/11_spend.py) | Who spent the money, and how early could we have known? |
| [`12_switch.py`](code/12_switch.py) | The model is down, or it's wrong. What do the customers get, and how fast? |
| [`13_tuesday.py`](code/13_tuesday.py) | Nobody deployed anything, and since Tuesday the labels are worse. |
| [`14_new_questions.py`](code/14_new_questions.py) | Something new happens to your customers. Which of three checks sees it? |
| [`desk.py`](code/desk.py) | The help desk of this chapter: label a ticket, find a help page, write a reply. |
| [`traced.py`](code/traced.py) | Tracing in small: every step notes when it ran, how long, and inside what. |

## Project

[`triage-ops`](project/README.md)
