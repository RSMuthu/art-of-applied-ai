# doc-search

A search engine for the papers of some made-up companies: a staff handbook, contracts, help pages, holiday houses and design documents. They come from the projects of chapters 10, 15, 17, 24 and 25. It puts chapter 9 into one place:

- `chunk` cuts at headings, keeps tables and code whole, and starts each chunk with the headings above it.
- `ingest` gives every chunk an id made from its file and its text. Running it again embeds only what changed, and removes what's gone.
- The name of the embedding model is part of the collection's name, so vectors of two models never mix.
- `search` filters by chapter, so `chapter=10` only looks in the handbook, and skips near copies.
- `doc_search.eval` measures recall and MRR for three ways to cut long documents, with 24 questions from `questions.json`.

## Run it

From the repository root, with Ollama running and `nomic-embed-text` pulled:

```bash
cd chapters/09-embeddings-and-vector-search/project
uv run python -m doc_search.core                  # load the pages
uv run fastapi dev doc_search/app.py
```

```bash
curl -s 'localhost:8000/search?q=Somebody+took+my+laptop&k=3'
curl -s 'localhost:8000/search?q=What+does+the+injured+rider+want&chapter=17'
```

The index is a folder, `data/qdrant`, and only one process can have it open. So stop the server before you load again. Set `DOCS_DB` for another place, and `COURSE_EMBED` for another model. The prefixes in `embed` are those of `nomic-embed-text`, so check them when you change the model.

## Measure it

```bash
uv run python -m doc_search.eval
```

## Tests

```bash
uv run pytest chapters/09-embeddings-and-vector-search/project -m "not llm"   # offline
uv run pytest chapters/09-embeddings-and-vector-search/project -m llm         # local model
```
