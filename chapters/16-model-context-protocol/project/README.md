# ticket-mcp

The tickets of a bike company, as an MCP server. A program on your machine can use it over stdio, and the rest of the company over HTTP with a token for each person.

```bash
cd chapters/16-model-context-protocol/project
uv run python -m ticket_mcp
```

It waits for messages on stdin, so nothing seems to happen. To use it, add it to a program that speaks MCP. Most of them read a file like this one:

```json
{
  "mcpServers": {
    "tickets": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/project", "python", "-m", "ticket_mcp"]
    }
  }
}
```

Over HTTP, each request needs a token from your login server:

```bash
TICKETS_ISSUER=https://login.example.com \
TICKETS_KEYS_URL=https://login.example.com/.well-known/jwks.json \
TICKETS_ADDRESS=https://tickets.example.com/mcp \
uv run python -m ticket_mcp --http
```

It listens on 127.0.0.1:8016. Put a proxy with TLS in front of it, and let nothing else reach the port.

## What it offers

| Kind | Name | What it does | Right |
|---|---|---|---|
| tool | `search_tickets` | Titles of tickets with all the words, ten at a time | `tickets:read` |
| tool | `read_ticket` | One ticket with its history | `tickets:read` |
| tool | `update_ticket` | Another team or status, written into the history with your name | `tickets:write` |
| resource | `ticket://{number}` | One ticket, for a person who picks it | `tickets:read` |
| prompt | `triage` | Which team, and what's next? | |

## Files

| File | What it does |
|---|---|
| `ticket_mcp/store.py` | The tickets in SQLite, without a word about MCP |
| `ticket_mcp/server.py` | Tools, resource, prompt, and the check of the rights |
| `ticket_mcp/tokens.py` | Is the token real, still valid, and for this server? |
| `tests/` | Everything through a real client, with good and bad tokens |

## Before you use it for real

- Ticket 4717 in the examples gives orders to "the assistant". The server marks the text as written by a customer, and a model may still follow it. The program that calls `update_ticket` should ask a person first.
- Every person with `tickets:read` sees every ticket. If teams mustn't see each other's tickets, add that to the queries in `store.py`.
- There's no limit for the number of calls. Add one in your proxy, for each person.
