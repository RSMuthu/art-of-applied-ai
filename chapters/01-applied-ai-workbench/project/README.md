# hello-llm

A FastAPI service with one job: send a question to a model and stream the answer back. It is small enough to read in one sitting, and it has the limits a public endpoint needs from its first day:

- `POST /chat` streams server-sent events: `text` for each piece, then `done` with `ok`, `cut_off` or `deadline`. If the model fails halfway, the client gets an `error` event.
- Input is capped at 20,000 characters, the answer at 500 tokens, the silence between two pieces at 30 seconds, and the whole answer at 60 seconds.
- A model server that is down gives a 503. A prompt that doesn't fit the context window gives a 400, because Ollama is told not to cut it.
- Startup loads the model, so no user waits for it. `GET /health` says whether the model server is up, which build is installed, and whether it is loaded.
- Every request writes one JSON line with tokens in, tokens out, seconds to the first word, total seconds and how it ended. The user's text is never logged.

## Run it

From the repository root, with Ollama running and `llama3.1:8b` pulled:

```bash
cd chapters/01-applied-ai-workbench/project
uv run fastapi dev hello_llm/app.py
```

```bash
curl -N localhost:8000/chat -H 'content-type: application/json' \
  -d '{"text": "Write a polite reminder for an invoice that is a week late."}'
```

```bash
curl -s localhost:8000/health
```

## Settings

| Variable | Default | What it does |
|---|---|---|
| `COURSE_MODEL` | `ollama_chat/llama3.1:8b` | Any LiteLLM model name. A hosted provider also needs its API key in the environment. |
| `OLLAMA_API_BASE` | `http://localhost:11434` | Where Ollama listens. |
| `MODEL_DIGEST` | not set | The build you tested, as printed by `/health`. The service refuses to start on any other. |

The Ollama-only settings (window size, keep-alive, refusing to cut a long prompt) are sent only when `COURSE_MODEL` starts with `ollama`.

## Tests

```bash
uv run pytest chapters/01-applied-ai-workbench/project -m "not llm"   # offline, model stubbed
uv run pytest chapters/01-applied-ai-workbench/project -m llm         # calls the local model
```
