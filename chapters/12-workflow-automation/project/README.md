# invoice-pipeline

A mail comes in, and a payment goes into the ledger. In between, a model reads the invoice, code checks it, and a person decides if the amount is large or the account is new.

```bash
cd chapters/12-workflow-automation/project
uv run uvicorn invoice_pipeline.app:app --port 8012
```

Send a mail:

```bash
curl -s localhost:8012/mails -H 'content-type: application/json' -d '{"text": "Invoice RT-2041 from Rad & Tat GmbH. Net 260.00, VAT 49.40, total 309.40 EUR. Pay to DE89 3704 0044 0532 0130 00 by 30 June."}'
```

The account is new, so the run waits. The answer has an `id`. Approve it:

```bash
curl -s localhost:8012/runs/ID/decision -H 'x-user: marek' -H 'content-type: application/json' -d '{"ok": true}'
```

Send the mail again, and nothing happens a second time. Stop the server in the middle of a run, start it, send the same mail, and the run goes on after its last finished step.

## Files

| File | What it does |
|---|---|
| `invoice_pipeline/flow.py` | The steps, the gate, the graph and the ledger |
| `invoice_pipeline/app.py` | The web service |
| `tests/` | The rules, with a stand-in for the model |

## Settings

| Variable | Default | Meaning |
|---|---|---|
| `INVOICE_DATA` | `data` | Folder for the ledger and the saved runs |
| `INVOICE_LIMIT` | `1000` | Above this amount, a person decides |
| `INVOICE_APPROVERS` | `marek,camille,jonas` | Who may decide, in this order, two days each |

## Before you use it for real

- `x-user` is a header that anybody can set. Take the user from a verified login token.
- The first approval of an account makes it known. In a company, a second person should confirm new accounts by phone.
- SQLite is enough for one server. For several, use the PostgreSQL checkpointer of LangGraph and a PostgreSQL ledger.
- Nothing here sends money. `post` writes a line into a table, and your bank's interface would come after it, with the same key.
