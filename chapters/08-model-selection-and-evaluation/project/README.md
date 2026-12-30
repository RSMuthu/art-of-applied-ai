# model-bakeoff

One eval set, many models. This project answers three questions: which model is good enough, which request needs the large one, and may this change go live?

- `bakeoff/cases.jsonl` holds the eval set, one case on each line. Replace it with your own.
- `bakeoff.core run` lets every model answer every case, and saves the answers, the times and the model's fingerprint.
- `bakeoff.core table` and `bakeoff.chart` show quality against time, and which models are on the frontier.
- `bakeoff.core gate` runs the cases again and compares with the saved run, case by case. It ends with exit code 1 if something broke, so a CI job stops there.
- `bakeoff.app` is a small web service that sends easy requests to the small model.

## Run it

From the repository root, with Ollama running:

```bash
cd chapters/08-model-selection-and-evaluation/project
uv run python -m bakeoff.core run
uv run python -m bakeoff.core table
uv run python -m bakeoff.chart                # writes results/frontier.svg
```

That runs three models, and `nemotron-3-nano:30b` alone is a download of 24 GB. For fewer models, name them:

```bash
uv run python -m bakeoff.core run ollama_chat/llama3.1:8b ollama_chat/mistral:latest
```

## Stop a bad change

The run that you saved is the baseline. Change your prompt or your model, and ask the gate:

```bash
uv run python -m bakeoff.core gate ollama_chat/llama3.1:8b
echo $?                                       # 0: nothing broke, 1: blocked
```

`results/` is ignored by git in this repository, because your machine isn't mine. In your own project, commit it. A baseline is only useful if everybody compares with the same one.

## Route requests

```bash
uv run fastapi dev bakeoff/app.py
curl -s localhost:8000/ask -H 'content-type: application/json' \
  -d '{"prompt": "Label this support ticket as billing, bug, account or feature_request. Reply with the label only.\n\nI paid twice."}'
```

The router looks up the three most similar eval cases. If the small model got all of them right, it gets the request. A request that looks like nothing in the eval set goes to the large model. So the router needs a saved run of the small model, and it's only as good as your cases.

## Your own cases

```json
{
  "group": "easy",
  "prompt": "Label this ticket as bug or billing.\n\nI was charged twice.",
  "check": "label",
  "answer": "billing",
  "labels": ["bug", "billing"]
}
```

In the file, each case is on one line. `check` is `label` (the only one named), `number` (the last number in the answer) or `contains`.

| Variable | Default |
|---|---|
| `BAKEOFF_CASES` | `bakeoff/cases.jsonl` |
| `BAKEOFF_RESULTS` | `results/` |
| `BAKEOFF_MODELS` | the three models, separated by commas |
| `BAKEOFF_SMALL`, `BAKEOFF_LARGE` | the first and the last of them |

## Tests

```bash
uv run pytest chapters/08-model-selection-and-evaluation/project -m "not llm"   # offline
uv run pytest chapters/08-model-selection-and-evaluation/project -m llm         # local model
```
