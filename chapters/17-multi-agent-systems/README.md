# 17. Multi-Agent Systems

## Set up

`uv sync --group agents` and `ollama pull llama3.1:8b`.

Run the snippets from this folder:

```bash
cd chapters/17-multi-agent-systems
uv run code/01_one_or_many.py
```

## Snippets

Each `code/NN_name.out.txt` holds the output of a real run.

| File | What it does |
|---|---|
| [`01_one_or_many.py`](code/01_one_or_many.py) | Ten questions about a company. One call, one agent, or three agents? |
| [`02_coupled.py`](code/02_coupled.py) | Two agents write one half of a program each. Do the halves fit together? |
| [`03_handoff.py`](code/03_handoff.py) | A mail goes from desk to desk, and the open wishes travel with it. |
| [`04_debate.py`](code/04_debate.py) | Three agents argue, or three agents vote. Which one gets more right? |
| [`05_crew.py`](code/05_crew.py) | A lead splits the question, three workers read at the same time, the lead writes. |
| [`06_telephone.py`](code/06_telephone.py) | Ten facts go through five agents, from message to message. How many arrive? |
| [`07_cost.py`](code/07_cost.py) | What will a team cost? Work it out before you build it. |
| [`08_same_thing.py`](code/08_same_thing.py) | Three researchers choose what to read. Do they choose the same? |
| [`09_bill.py`](code/09_bill.py) | Every agent may hire helpers. And the helpers? This one runs without a model. |
| [`10_wrong_fact.py`](code/10_wrong_fact.py) | One worker brings a wrong number. Does anybody notice? |
| [`11_waiting.py`](code/11_waiting.py) | Every agent waits for another one, and nobody is broken. It needs no model. |
| [`crew.py`](code/crew.py) | What the snippets share: twelve documents, and a model with a meter. |

## Project

[`due-diligence-crew`](project/README.md)
