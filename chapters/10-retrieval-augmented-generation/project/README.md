# policy-qa

An assistant that answers questions about an employee handbook. It puts chapter 10 into one place:

- A user's groups and today's date decide which pages are searched at all. A secret page never gets near the model.
- Two searches, by meaning and by words, each give their ten best pages. Reciprocal rank fusion makes one list of them.
- The model reads each page of the shortlist next to the question, and the four best ones go into the prompt.
- The answer comes with a quote. If the quoted sentence isn't on the page, or doesn't fit the question, the user gets "I can't find that in the handbook".
- A follow-up such as "And in Spain?" is rewritten before the search.
- When a file changes, the next question sees it. Only new texts are embedded.

The handbook in `handbook/` belongs to Kestrel Bikes, a company that we made up. Each file starts with its rights and its dates:

```text
---
title: Vacation 2025
access: all
valid_from: 2025-01-01
valid_to: 2025-12-31
---
```

## Run it

From the repository root, with Ollama running and `llama3.1:8b` and `nomic-embed-text` pulled:

```bash
cd chapters/10-retrieval-augmented-generation/project
uv run fastapi dev policy_qa/app.py
```

```bash
curl -s localhost:8000/ask -H 'x-user: ana' -H 'content-type: application/json' \
  -d '{"question": "Somebody stole my laptop. Who do I call?"}'
curl -s localhost:8000/ask -H 'x-user: ana' -H 'content-type: application/json' \
  -d '{"question": "And how long do I have to report it to the police?",
       "history": ["Employee: Somebody stole my laptop.", "Assistant: Call 4400."]}'
```

Ask about plans for the Lyon office as `ana`, and then as `olga`, who is on the board.

The header `x-user` stands in for a login. In your product, take the user from a verified token, and the groups from the system that manages them. Never take either from the request body.

## Your own handbook

Point `POLICY_HANDBOOK` at a folder of Markdown files with the header above. A file without `access` stops the start, because a page with unknown rights is worse than a missing one.

| Variable | Default |
|---|---|
| `POLICY_HANDBOOK` | `handbook/` |
| `COURSE_MODEL` | `ollama_chat/llama3.1:8b` |
| `COURSE_EMBED` | `ollama/nomic-embed-text` |

The reranker reads the odds of the word "yes" from Ollama's own interface, so it needs a model in Ollama. With a hosted model, replace `rerank` with a cross-encoder or a reranking service.

## Measure it

```bash
uv run python -m policy_qa.eval
```

## Tests

```bash
uv run pytest chapters/10-retrieval-augmented-generation/project -m "not llm"   # offline
uv run pytest chapters/10-retrieval-augmented-generation/project -m llm         # local model
```
