# ai-gateway

One door for all your apps and all your models. It speaks the language of OpenAI's API, so a program only needs another address and another key.

```bash
cd chapters/20-model-deployment/project
uv run python -m ai_gateway.keys shop-cork 5       # a key with 5 dollars a month
uv run fastapi dev ai_gateway/app.py
```

The key is shown once. Then ask something:

```bash
curl http://127.0.0.1:8000/v1/chat/completions \
  -H "Authorization: Bearer sk-..." -H "Content-Type: application/json" \
  -d '{"model": "fast", "messages": [{"role": "user", "content": "Why do bikes stay up?"}]}'
```

## What happens with a question

1. **The key.** We only store its hash. An unknown key gets a 401.
2. **The pace.** At most 120 questions a minute for each key.
3. **The cache.** If the same key has asked exactly the same in the last ten minutes, with temperature 0, the old answer goes out for free.
4. **The money.** The most expensive case is blocked before the call. What isn't used comes back after it, also when something fails.
5. **The seat.** Four answers at the same time, and 20 people in the line. The next one gets a 503.
6. **The model.** The first one in the list that begins to write gets the job.

Each call leaves one line in the log, with name, model, tokens, seconds and dollars, and without the text.

`gateway.toml` has the models, their prices and all limits. `seats` should be the same number as `OLLAMA_NUM_PARALLEL` on your Ollama server, and that's 1 if you haven't set it.

## The load test

```bash
uv run python -m ai_gateway.load sk-...
```

One person asks 20 questions, then four people at the same time, then eight. `load.out.txt` is our run with one seat, and `load_4_seats.out.txt` the one with four. It sends 60 questions, so don't run it against a server that others are using.

## In containers

```bash
docker compose up --build
docker compose exec gateway .venv/bin/python -m ai_gateway.keys shop-cork 5
```

On a Mac, a container can't use the GPU. The first lines of `compose.yaml` say how to let Ollama run outside.

## Files

| File | What it does |
|---|---|
| `ai_gateway/core.py` | Keys and money, the door, the pace, the cache, and the list of models |
| `ai_gateway/app.py` | The web server, with `/v1/chat/completions` and `/metrics` |
| `ai_gateway/keys.py` | Makes a new key |
| `ai_gateway/load.py` | The load test |
| `tests/` | With stand-ins for the models: no money, a broken model, half an answer, 300 questions at once |

It counts the pace, the line and the cache in its own memory, so it's made for one server. For two, move these into Redis, or take LiteLLM's proxy. It knows no tools and no pictures yet, and says so with a 422. And it has no https. Put a web server in front that does.
