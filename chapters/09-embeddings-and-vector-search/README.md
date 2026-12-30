# 09. Embeddings and Vector Search

## Set up

`uv sync --group rag` and `ollama pull nomic-embed-text`. The project and the snippets 03, 06 and 07 search the papers of made-up companies in the projects of chapters 10, 15, 17, 24 and 25, so keep those folders.

Run the snippets from this folder:

```bash
cd chapters/09-embeddings-and-vector-search
uv run code/01_meaning.py
```

## Snippets

Each `code/NN_name.out.txt` holds the output of a real run.

| File | What it does |
|---|---|
| [`01_meaning.py`](code/01_meaning.py) | Six sentences as points, and how close they are to each other. |
| [`02_search.py`](code/02_search.py) | Exact search: one matrix multiplication and a sort. How far does it go? |
| [`03_chunking.py`](code/03_chunking.py) | Cut the papers of some companies in two ways, and count what got broken. |
| [`04_graph_search.py`](code/04_graph_search.py) | Approximate search on a graph: walk from neighbour to neighbour towards the query. |
| [`05_qdrant.py`](code/05_qdrant.py) | The same search in a vector database, with a filter, an update and a delete. |
| [`06_measure.py`](code/06_measure.py) | Recall and MRR for three ways to cut documents, with 24 questions. |
| [`07_two_models.py`](code/07_two_models.py) | The index was made with one model, and the query with another. |
| [`08_duplicates.py`](code/08_duplicates.py) | Ten copies of one page fill the results. Skip what's nearly the same. |
| [`09_prefixes.py`](code/09_prefixes.py) | Does the search find the answer, or a question that looks like the query? |
| [`embed.py`](code/embed.py) | Texts to unit vectors, shared by the numbered snippets. |

## Project

[`doc-search`](project/README.md)
