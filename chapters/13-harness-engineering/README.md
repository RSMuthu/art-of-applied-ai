# 13. Harness Engineering

## Set up

`uv sync --group agents` and `ollama pull llama3.1:8b`.

Run the snippets from this folder:

```bash
cd chapters/13-harness-engineering
uv run code/01_two_harnesses.py
```

## Snippets

Each `code/NN_name.out.txt` holds the output of a real run.

| File | What it does |
|---|---|
| [`01_two_harnesses.py`](code/01_two_harnesses.py) | The same model, the same eight tasks, and two harnesses around it. |
| [`02_harness.py`](code/02_harness.py) | A whole agent harness: a table of tools, a loop, a budget, and a trace. |
| [`03_permissions.py`](code/03_permissions.py) | Three kinds of tools: look, change, destroy. The last kind needs a person. |
| [`04_escapes.py`](code/04_escapes.py) | Eight programs that want out, or want too much. A fresh sandbox for each one. |
| [`05_code_mode.py`](code/05_code_mode.py) | One tool call at a time, or one short program? Six questions about 24 files. |
| [`06_hooks.py`](code/06_hooks.py) | One place before each tool call, and one after it. Three rules hang there. |
| [`07_harnessweaver.py`](code/07_harnessweaver.py) | The project's harness.yaml, with a real model and three tasks. |
| [`08_wrong_folder.py`](code/08_wrong_folder.py) | Somebody says: clean up the old exports. Which folder does the tool clean? |
| [`09_no_budget.py`](code/09_no_budget.py) | An agent that never finishes, with and without a budget. No model needed. |
| [`10_keys_in_trace.py`](code/10_keys_in_trace.py) | The trace is the first thing you open when something breaks. Who else opens it? |
| [`11_open_any_path.py`](code/11_open_any_path.py) | The sandbox held. The function that we passed in was the hole. |
| [`drive.py`](code/drive.py) | A small company drive in a temporary folder, and four tools to work with it. |

## Project

[`guarded-agent`](project/README.md)
