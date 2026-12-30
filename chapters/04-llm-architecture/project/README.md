# llm-xray

A command-line tool that looks inside a local model. It answers the four questions you should ask about any model before you build on it:

- How many tokens does my text take, and how much more in another language?
- How fast does it read, how fast does it write, and does the prompt cache work?
- How much do the answers vary at different temperatures?
- How much memory do the weights and the KV cache need for my context length?

## Run it

From this folder, with Ollama running and `llama3.1:8b` pulled:

```bash
uv run python -m llm_xray tokens
```

```bash
uv run python -m llm_xray tokens "Bitte senden Sie die Rechnung noch einmal." "Please send the invoice again."
```

```bash
uv run python -m llm_xray speed --lines 200
```

```bash
uv run python -m llm_xray sampling --times 20
```

```bash
uv run python -m llm_xray memory --context 8192 32768
```

`memory --parameters 70` keeps this model's layers and heads and changes the number of weights, so use it for a rough idea only. For exact numbers, point the tool at the other model.

## Settings

| Variable | Default | Use |
|---|---|---|
| `COURSE_MODEL` | `ollama_chat/llama3.1:8b` | The model to look at. The part before the slash is ignored, because the tool talks to Ollama directly. |
| `OLLAMA_API_BASE` | `http://localhost:11434` | Where Ollama runs |

The tool uses Ollama's own API and not LiteLLM, because the timing fields and the model's shape aren't part of the common format.

## Test it

```bash
uv run pytest . -m "not llm"
```

The tests marked `llm` run every command against the model.
