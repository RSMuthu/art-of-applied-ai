# 10. Retrieval-Augmented Generation

## Set up

`uv sync --group rag`, `ollama pull llama3.1:8b` and `ollama pull nomic-embed-text`.

Run the snippets from this folder:

```bash
cd chapters/10-retrieval-augmented-generation
uv run code/01_closed_book.py
```

## Snippets

Each `code/NN_name.out.txt` holds the output of a real run.

| File | What it does |
|---|---|
| [`01_closed_book.py`](code/01_closed_book.py) | Ask a model about a company it has never heard of. Then give it the page. |
| [`02_rag.py`](code/02_rag.py) | RAG in one page: find the right chunks, and answer only from them. |
| [`03_hybrid.py`](code/03_hybrid.py) | Search by meaning, by words, and by both: which one finds the right page? |
| [`04_rerank.py`](code/04_rerank.py) | A second look: the language model reads each candidate next to the question. |
| [`05_rewrite.py`](code/05_rewrite.py) | People don't type search queries. Three ways to turn a message into one. |
| [`06_graph.py`](code/06_graph.py) | Some questions need every page about a person. Build a graph, and follow it. |
| [`07_agent.py`](code/07_agent.py) | The second search depends on the first. Let the model decide what to look up. |
| [`08_evaluate.py`](code/08_evaluate.py) | Score the search and the answer separately, or you'll repair the wrong half. |
| [`09_permissions.py`](code/09_permissions.py) | An employee asks about a secret plan. Where does the check have to be? |
| [`10_old_pages.py`](code/10_old_pages.py) | The index has the rules of two years. Which ones does the assistant quote? |
| [`11_lost_title.py`](code/11_lost_title.py) | The right page is in the prompt, and the answer is wrong. It lost its title. |
| [`12_pdf_table.py`](code/12_pdf_table.py) | What's inside a PDF? Not a table: a list of texts, each with a place on the page. |
| [`handbook.py`](code/handbook.py) | The handbook of Kestrel Bikes, a company that doesn't exist, cut at its headings. |
| [`questions.py`](code/questions.py) | Questions for the handbook: the kind, the right chunk, and a fact in the answer. |

## Project

[`policy-qa`](project/README.md)
