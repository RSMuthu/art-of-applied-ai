# support-copilot

Drafts answers for Tallybook's support desk. A person sends them, until the switch says otherwise.

| File | What it does |
|---|---|
| `docs/design.md`, `docs/decisions/` | What it's for, the walls, and what we've decided |
| `docs/launch-review.md` | Should it go to customers? |
| `support_copilot/app.py` | The service: tickets in, drafts and decisions out, and the switch |
| `support_copilot/desk.py` | Opens the files, works on a ticket, and tries again after a break |
| `support_copilot/graph.py` | The way of a ticket, as a LangGraph graph that can wait for days |
| `support_copilot/steps.py` | Look up, write, check |
| `support_copilot/server.py` | What the copilot may look at, as an MCP server for one ticket. It only reads |
| `support_copilot/store.py` | Customers, tickets, and everything that anybody has done with them |
| `support_copilot/exam.py`, `evals/cases.toml` | 20 tickets, and what Dunja wants to see |
| `help/` | The help pages, with the same header as in chapter 10 |

It imports the projects of chapters 5, 10, 21 and 23 from their folders.

## Run it

From the root of the repository, with Ollama running:

```bash
uv sync --all-groups
```

```bash
cd chapters/25-capstone/project
```

The service needs three keys. Without them, nobody gets in.

```bash
MAIL_KEY=try-mail SUPPORT_KEY=try-support ADMIN_KEY=try-admin uv run fastapi dev support_copilot/app.py
```

A ticket comes in:

```bash
curl -s localhost:8000/tickets -H 'x-key: try-mail' -H 'content-type: application/json' -d '{"sender": "ines@harbour.example", "text": "How do I add our logo?"}'
```

Who's waiting for a person?

```bash
curl -s localhost:8000/waiting -H 'x-key: try-support'
```

Dunja reads the draft and sends her own version:

```bash
curl -s localhost:8000/tickets/1/decision -H 'x-key: try-support' -H 'content-type: application/json' -d '{"who": "Dunja", "answer": "Hi Ines, open Settings, then Design."}'
```

From now on, one customer in ten gets simple answers without a person:

```bash
curl -s localhost:8000/switch -H 'x-key: try-admin' -H 'content-type: application/json' -d '{"who": "Dunja", "why": "100 drafts read, 1 wrong", "alone": 10}'
```

The exam ends with exit code 1 if anything goes out alone that shouldn't:

```bash
uv run python -m support_copilot.exam
```

## Tests

They play the model, so they need neither Ollama nor a network:

```bash
uv run pytest
```
