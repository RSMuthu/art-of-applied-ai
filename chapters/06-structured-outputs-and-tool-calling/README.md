# 06. Structured Outputs and Tool Calling

## Set up

`ollama pull llama3.1:8b`.

Run the snippets from this folder:

```bash
cd chapters/06-structured-outputs-and-tool-calling
uv run code/01_free_text.py
```

## Snippets

Each `code/NN_name.out.txt` holds the output of a real run.

| File | What it does |
|---|---|
| [`01_free_text.py`](code/01_free_text.py) | Ask for an amount in prose, and fish it out with a regular expression. |
| [`02_ask_for_json.py`](code/02_ask_for_json.py) | Three ways to get JSON: say please, switch on JSON mode, or send a schema. |
| [`03_mask.py`](code/03_mask.py) | Constrained decoding by hand: cross out every token that would break the rules. |
| [`04_repair.py`](code/04_repair.py) | Check what the schema can't, and send the error back to the model. |
| [`05_tool_loop.py`](code/05_tool_loop.py) | The tool-call loop: the model proposes a call, and this code decides and runs it. |
| [`06_tool_design.py`](code/06_tool_design.py) | The same job for the model behind three sets of tools. Which one does it get right? |
| [`07_pay_twice.py`](code/07_pay_twice.py) | A payment, a lost reply and a retry, without and with an idempotency key. |
| [`08_categories.py`](code/08_categories.py) | A category as free text, and the same category as an enum. |
| [`09_cut_off.py`](code/09_cut_off.py) | JSON that stops in the middle, and the one field that says so. |
| [`10_big_result.py`](code/10_big_result.py) | A tool that returns every row, and one that returns the answer and a few rows. |
| [`receipts.py`](code/receipts.py) | Twelve receipts, as people paste them, and the record behind each one. |

## Project

[`expense-extractor`](project/README.md)
