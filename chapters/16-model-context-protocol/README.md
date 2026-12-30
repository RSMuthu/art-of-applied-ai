# 16. Model Context Protocol

## Set up

`uv sync --group mcp --group orchestration` and `ollama pull llama3.1:8b`.

Run the snippets from this folder:

```bash
cd chapters/16-model-context-protocol
uv run code/01_by_hand.py
```

## Snippets

Each `code/NN_name.out.txt` holds the output of a real run.

| File | What it does |
|---|---|
| [`01_by_hand.py`](code/01_by_hand.py) | An MCP server without a library, and a real MCP client that talks to it. |
| [`02_server.py`](code/02_server.py) | What does a client see of our server? And what happens when it asks for nonsense? |
| [`03_agent.py`](code/03_agent.py) | An agent gets its tools from an MCP server. It can't tell them from our own. |
| [`04_remote.py`](code/04_remote.py) | The same server on the network. Who may come in, and what may they do? |
| [`05_too_much.py`](code/05_too_much.py) | One tool call that fills the whole context, and the same tool with a limit. |
| [`06_poisoned.py`](code/06_poisoned.py) | A tool whose description talks to the model. And a list of tools we've checked. |
| [`07_leak.py`](code/07_leak.py) | A stranger's issue, a private repository, and one agent that can reach both. |
| [`08_versions.py`](code/08_versions.py) | An old client, a client of today and one from the future meet our server. |
| [`09_agent_to_agent.py`](code/09_agent_to_agent.py) | Our agent asks the agent of a supplier. It has a card, and the work is a task. |
| [`server.py`](code/server.py) | The ticket system as an MCP server: three tools, a resource and a prompt. |
| [`tickets.py`](code/tickets.py) | The ticket system of Kestrel Bikes, small enough to read. No protocol in here. |

## Project

[`ticket-mcp`](project/README.md)
