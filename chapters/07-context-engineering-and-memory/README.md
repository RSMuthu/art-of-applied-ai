# 07. Context Engineering and Memory

## Set up

`ollama pull llama3.1:8b` and `ollama pull nomic-embed-text`.

Run the snippets from this folder:

```bash
cd chapters/07-context-engineering-and-memory
uv run code/01_budget.py
```

## Snippets

Each `code/NN_name.out.txt` holds the output of a real run.

| File | What it does |
|---|---|
| [`01_budget.py`](code/01_budget.py) | A context builder: every part has a place, a limit, and a rule for cuts. |
| [`02_four_memories.py`](code/02_four_memories.py) | The same chat, remembered in four ways: tokens against right answers. |
| [`03_drift.py`](code/03_drift.py) | Summarise a summary again and again, or go back to the source each time. |
| [`04_long_term.py`](code/04_long_term.py) | Long-term memory in SQLite: store, find by meaning, update and forget. |
| [`05_what_to_keep.py`](code/05_what_to_keep.py) | Let the model decide what's worth remembering, one message at a time. |
| [`06_layout.py`](code/06_layout.py) | Five turns of a chat in three layouts. How much can the cache keep? |
| [`07_long_session.py`](code/07_long_session.py) | The same eight questions after a short, a long and a very long session. |
| [`08_goes_wrong.py`](code/08_goes_wrong.py) | Eight simple questions, with a clean context and with five spoiled ones. |
| [`09_extra_tools.py`](code/09_extra_tools.py) | Eight questions that need no tool. What happens if there are tools anyway? |
| [`conversation.py`](code/conversation.py) | A long chat with an invoicing assistant, and what a good assistant remembers. |

## Project

[`memory-chat`](project/README.md)
