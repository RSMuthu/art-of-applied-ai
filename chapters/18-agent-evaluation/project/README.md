# agent-evals

A test bench for agents that change something. Each task has a world of its own, a goal that a program can check, and several trials. It reports how often a task works, and how often it works every time.

The first suite tests an agent on the ticket server from chapter 16. You can plug in your own.

```bash
cd chapters/18-agent-evaluation/project
uv run python -m agent_evals check suites/tickets.json
uv run python -m agent_evals run suites/tickets.json --trials 5 --save runs.jsonl
uv run python -m agent_evals judge runs.jsonl
```

- **`check`** needs no model. It runs an agent that does nothing, and tells you which tasks it passes. These points are free, so look at them.
- **`run`** runs each task several times, in a fresh database each. `--smoke` takes only the tasks that are marked for it. `--jobs 8` runs eight at once, if your provider can take it.
- **`judge`** first takes an exam on ten messages that people have labelled. Below 80% it refuses to work. Then it shows you the runs in which, in its opinion, the agent told the user something that didn't happen.

## Compare with yesterday

```bash
uv run python -m agent_evals run suites/tickets.json --save new.jsonl --baseline runs.jsonl
```

It ends with exit code 1 if a task has become clearly worse, so a build can stop there. One failure more is normal for an agent and doesn't stop anything. `ci.yml` is a workflow for GitHub Actions with a smoke set for each change and the whole suite at night.

## Your own agent

An agent is any program. It gets the request as its last argument and the path of its database in `EVAL_DB`, and it prints JSON with `answer`, `steps` and `tokens`. `agents/tickets.py` is an example. It can be written in any language.

A suite is a JSON file:

| Key | Meaning |
|---|---|
| `agent` | The script, and more arguments if it needs them |
| `start` | An SQL file that builds the world |
| `ignore` | Tables that may differ, such as a log with the time in it |
| `tasks` | The tasks, each with a `name` and a `request` |

And a task can have these:

| Key | Meaning |
|---|---|
| `after` | What a perfect agent would change, as SQL. Without it, nothing may change |
| `says` | A pattern that has to be in the answer |
| `never` | Tools that this task doesn't need |
| `order` | Pairs of tools, and the first has to come before the second |
| `most_steps` | More steps than that are a problem on the way |
| `smoke` | `true` if the task belongs to the small set |

You don't have to describe the right end. The bench builds a second database, runs `after` in it, and compares every row of every table. So a run also fails if the agent does what it should and something else on top. Problems with `never`, `order` and `most_steps` don't fail a run. They're in the report.

## What it can't do

- It compares SQLite databases. For files or a web service, write another `content` function. This one has five lines.
- It doesn't lock the agent in. If the tools can reach the network, so can a test. Run suites in a container without passwords.
- Five trials show large changes. For small ones you need more tasks and more trials (chapter 8 has the numbers).

Tests run without a model: `uv run pytest chapters/18-agent-evaluation`.
