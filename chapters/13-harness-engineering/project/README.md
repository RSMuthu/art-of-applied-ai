# guarded-agent

An agent for a folder full of files. It lists, reads, writes and deletes. Deleting and overwriting wait for your yes, deleted files go into a trash folder, and keys never reach the model.

Take a copy of a folder first:

```bash
cd chapters/13-harness-engineering/project
cp -R ~/some/folder /tmp/drive
uv run python -m guarded_agent /tmp/drive "Which files are about bikes?"
```

The third argument picks the harness:

| Argument | What runs |
|---|---|
| `weaver` (default) | HarnessWeaver, with the rules in `harness.yaml` |
| `by_hand` | The loop from section 2, with the locks and hooks from this chapter |
| `by_code` | For questions about sizes, dates and names: the model writes a program, and Monty runs it |

## Files

| File | What it does |
|---|---|
| `harness.yaml` | Budgets, approvals, the policy and the search for keys |
| `tools/*.tool.yaml` | One file for each tool: what it does, what it changes, and who has to agree |
| `prompts/files@1.md` | The prompt, with its version in the name |
| `guarded_agent/drive.py` | The four tools, and the check that a path stays inside |
| `guarded_agent/plugin.py` | The question before overwriting, and the model through LiteLLM |
| `guarded_agent/weaver.py`, `by_hand.py`, `by_code.py` | The three ways to run it |
| `tests/` | The same four rules for both harnesses, with a stand-in for the model |

## Settings

| Variable | Default | Meaning |
|---|---|---|
| `COURSE_MODEL` | `ollama_chat/llama3.1:8b` | The model, for all three ways |

## Before you use it for real

- The command line asks you, and takes your yes as the yes of the owner. In a team, the approval has to come from the owner's own login.
- The agent runs with your rights. Give it an account that sees only its folder, so a mistake in our code isn't the last door.
- The search for keys knows a few patterns. It won't find a password in a sentence. Keep secrets out of the drive.
- Nothing empties `.trash`. Decide who does, and after how many days.
