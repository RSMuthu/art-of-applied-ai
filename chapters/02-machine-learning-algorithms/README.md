# 02. Machine Learning Algorithms

## Set up

`ollama pull llama3.1:8b` and `ollama pull nomic-embed-text`. The project and `12_model_or_llm.py` download the Banking77 dataset (1.1 MB, PolyAI, CC BY 4.0) on the first run.

Run the snippets from this folder:

```bash
cd chapters/02-machine-learning-algorithms
uv run code/01_fit_a_line.py
```

## Snippets

Each `code/NN_name.out.txt` holds the output of a real run.

| File | What it does |
|---|---|
| [`01_fit_a_line.py`](code/01_fit_a_line.py) | Learning is turning two numbers until the error stops shrinking. |
| [`02_logistic.py`](code/02_logistic.py) | Logistic regression from scratch: a line, squashed into a probability. |
| [`03_tree_from_scratch.py`](code/03_tree_from_scratch.py) | A decision tree is nested ifs, chosen by the data. Boosting adds up many trees. |
| [`04_kmeans.py`](code/04_kmeans.py) | k-means from scratch: group support tickets without telling it any categories. |
| [`05_ticket_map.py`](code/05_ticket_map.py) | PCA from scratch: 768 numbers per ticket, squeezed down to a few. |
| [`06_sklearn.py`](code/06_sklearn.py) | The same models from scikit-learn, each judged on five different splits. |
| [`07_threshold.py`](code/07_threshold.py) | A model gives a probability. What you do with it depends on what mistakes cost. |
| [`08_leakage.py`](code/08_leakage.py) | 99% offline, useless live: a column that is filled in after the answer is known. |
| [`09_rare_class.py`](code/09_rare_class.py) | The model that is 97% right and never finds what you built it for. |
| [`10_skew.py`](code/10_skew.py) | Same model, same invoices, different answers: the API builds features its own way. |
| [`11_drift.py`](code/11_drift.py) | Nobody touched the model. The customers changed. |
| [`12_model_or_llm.py`](code/12_model_or_llm.py) | The project's comparison: 1,000 bank messages, a classifier, an LLM, and both. |
| [`invoices.py`](code/invoices.py) | Made-up Tallybook invoices with a known pattern, to check what a model learns. |

## Project

[`ticket-priority`](project/README.md)
