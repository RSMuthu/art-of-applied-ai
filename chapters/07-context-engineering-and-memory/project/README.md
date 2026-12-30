# memory-chat

A FastAPI chat that remembers its users. It puts chapter 7 into one place:

- `window` builds the prompt in a stable order: rules, summary, recent turns, and then the facts together with the question.
- `learn` takes one note after each answer, with a schema that allows seven topics. Code rejects a note if a name or a number in it never occurred in the message.
- `compact` summarizes the older half once the recent turns pass 600 tokens. It always reads the turns themselves, never the last summary.
- Every answer is stored with the window that produced it.
- `DELETE /memory` removes the facts, turns, summaries and windows of a user.

## Run it

From the repository root, with Ollama running and `llama3.1:8b` pulled:

```bash
cd chapters/07-context-engineering-and-memory/project
uv run fastapi dev memory_chat/app.py
```

```bash
curl -s localhost:8000/chat -H 'content-type: application/json' -H 'x-user: priya' \
  -d '{"text": "Hi, I am Priya. My payment terms are 30 days."}'
curl -s localhost:8000/chat -H 'content-type: application/json' -H 'x-user: priya' \
  -d '{"text": "My payment terms are 14 days from now on."}'
curl -s localhost:8000/memory -H 'x-user: priya'
curl -s localhost:8000/debug/2 -H 'x-user: priya'      # what the model saw
curl -s -X DELETE localhost:8000/memory -H 'x-user: priya'
```

The `X-User` header stands for your login. Set it on your server and never accept it from a browser, because whoever chooses it reads that user's memory.

Chats are stored in `data/chat.db`. Set `CHAT_DB` for another place, `CHAT_HISTORY_TOKENS` for a longer or shorter history, and `COURSE_MODEL` for another model.

## Known limits

- One message gives one note at most. In "I'm Priya, I run a design studio in Leeds", the city gets lost.
- `llama3.1:8b` stores a task such as "Send Birch a reminder" as a wish about reminders. That replaces an earlier wish. Check `GET /memory`, or try a larger model.
- The summary isn't checked against the turns.

## Tests

```bash
uv run pytest chapters/07-context-engineering-and-memory/project -m "not llm"   # offline
uv run pytest chapters/07-context-engineering-and-memory/project -m llm         # local model
```
