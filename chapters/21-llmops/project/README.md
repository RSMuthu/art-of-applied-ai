# triage-ops

Chapter 5's `ticket-triage` in operation. It uses that project as it is, and adds what you need when customers depend on it.

| File | What it does |
|---|---|
| `triage_ops/app.py` | The service: tickets in, labels out, repairs, a report and the switch |
| `triage_ops/release.py` | Which version is live, who gets the canary, and who changed it and why |
| `triage_ops/labels.py` | One ticket: the cap for the customer, the model, and simple rules if it fails |
| `triage_ops/store.py` | SQLite: the numbers stay, the words go after 30 days |
| `triage_ops/gate.py` | Compares a version with the live one, with a cache and a limit for calls |
| `triage_ops/watch.py` | Compares the repairs of the canary with the rest, and takes it back if it's worse |
| `triage_ops/tracing.py` | OpenTelemetry around each request and each call to a model |
| `triage_ops/drill.py` | A bad release, a dead model and the switch, on a quiet day |
| `ci.yml` | The gate as a GitHub Actions workflow |

## Run it

From the root of the repository, with Ollama running:

```bash
uv sync --group llmops
```

```bash
cd chapters/21-llmops/project
```

The service needs two keys. Without them, nobody gets in.

```bash
SUPPORT_KEY=try-support ADMIN_KEY=try-admin uv run fastapi dev triage_ops/app.py
```

Send a ticket:

```bash
curl -s localhost:8000/tickets -H 'x-key: try-support' -H 'content-type: application/json' -d '{"customer": "bike-barn", "text": "We were charged twice for March."}'
```

A colleague repairs a label. Put in the `id` from the answer:

```bash
curl -s localhost:8000/tickets/ID/labels -H 'x-key: try-support' -H 'content-type: application/json' -d '{"category": "billing", "urgency": "normal"}'
```

Turn the switch:

```bash
curl -s localhost:8000/switch -H 'x-key: try-admin' -H 'content-type: application/json' -d '{"who": "you", "why": "the model writes nonsense", "mode": "rules"}'
```

May v2 go out? This stops with exit code 1 if it breaks more than two tickets:

```bash
uv run python -m triage_ops.gate v2
```

And the drill, which takes two or three minutes on a laptop:

```bash
uv run python -m triage_ops.drill
```

To see the traces, start Phoenix in another terminal, and set `OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:6006` for the service:

```bash
PHOENIX_TELEMETRY_ENABLED=false uv run --group llmops phoenix serve
```

## Settings

| Variable | Default | |
|---|---|---|
| `SUPPORT_KEY`, `ADMIN_KEY` | none | Without a key, the door stays shut |
| `TRIAGE_DB` | `triage.db` | Answers and words |
| `TRIAGE_RELEASE` | `release.json` | The live version, the canary, the switch and the history |
| `TOKENS_A_DAY` | 200000 | The cap for one customer. Above it, they get the rules |
| `TRACE_WORDS` | off | `yes` puts the words of the customers into the traces |
| `DOLLARS_IN`, `DOLLARS_OUT` | 3, 15 | Your price for a million tokens, for the report |

## Before you use it for real

- SQLite and one JSON file are enough for one server. With two, put both into a database that they share.
- `store.clean()` has to run once a day. A cron job is enough.
- The canary only knows what colleagues repair. If nobody looks at the tickets, it never rings.
- Behind the internet, put HTTPS and your own login in front of it. Two shared keys are for a small team.

## Tests

```bash
uv run pytest chapters/21-llmops/project
```
