# expense-extractor

A FastAPI service that turns receipt text into a checked record. It puts chapter 6 into one place:

- `extract` sends a schema with the request, so the answer always has the right shape. Then it checks what a schema can't: the total has to occur on the receipt, and the date has to be in the last year. A failed check goes back to the model, twice at most. After that the caller gets a 422, and a person looks.
- Every `POST /expenses` needs an `Idempotency-Key`. The same key returns the stored record and doesn't call the model again. The same key with another receipt is an error.
- The policy check is plain code, because every expense needs it.
- `POST /ask` answers questions with two tools that only read. The reply lists the calls, so you can see where an answer comes from.

## Run it

From the repository root, with Ollama running and `llama3.1:8b` pulled:

```bash
cd chapters/06-structured-outputs-and-tool-calling/project
uv run fastapi dev expense_extractor/app.py
```

The checks compare with today's date, so use a receipt from the last twelve months:

```bash
curl -s localhost:8000/expenses -H 'content-type: application/json' \
  -H 'idempotency-key: expense-1042' \
  -d '{"text": "Dinner, Hotel Adler, 2026-10-22, 1.240,00 EUR"}'
```

Send it a second time and look at `repeated`. Then ask:

```bash
curl -s localhost:8000/ask -H 'content-type: application/json' \
  -d '{"text": "How much did we spend on meals in October 2026?"}'
```

Expenses are stored in `data/expenses.db`. Set `EXPENSES_DB` for another place, and `COURSE_MODEL` for another model. The exchange rates and limits at the top of `core.py` are made up.

## Tests

```bash
uv run pytest chapters/06-structured-outputs-and-tool-calling/project -m "not llm"   # offline
uv run pytest chapters/06-structured-outputs-and-tool-calling/project -m llm         # local model
```
