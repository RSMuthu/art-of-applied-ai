# ticket-triage

A FastAPI service that labels a support ticket with a category and an urgency. It is the chapter 5 prompt, packaged the way you would ship it:

- Prompts live in `triage/prompts/v1.yaml` and `v2.yaml`. Each file names the model it was tested on and an owner. `v1` is the full prompt with six examples as chat turns. `v2` is the compressed version.
- `triage/core.py` validates every reply against the allowed labels and retries once with the validation error. It flags tickets that look like injection attempts for a human to check.
- `triage/eval.py` scores a prompt version on the 40 labelled tickets and exits non-zero below a bar. Run it in CI before any prompt or model change ships.
- Every response reports prompt tokens, completion tokens and latency, so cost changes show up per request.

## Run it

From the repository root, with Ollama running and `llama3.1:8b` pulled:

```bash
cd chapters/05-prompt-engineering/project
uv run fastapi dev triage/app.py
```

```bash
curl -s localhost:8000/triage -H 'content-type: application/json' \
  -d '{"text": "I was charged twice for March. Please refund one.", "prompt_version": "v2"}'
```

Score a prompt version, failing below 70% of tickets with both labels right:

```bash
uv run python -m triage.eval --prompt v2 --min 0.70
```

Set `TRIAGE_PROMPT` to change the default version, and `TRIAGE_MODEL` to try another model without editing a prompt file. Run the eval after either change.

## Tests

```bash
uv run pytest chapters/05-prompt-engineering/project          # offline, model stubbed
uv run pytest chapters/05-prompt-engineering/project -m llm   # calls the local model
```
