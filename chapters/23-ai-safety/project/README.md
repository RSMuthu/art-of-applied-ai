# safety-layer

Chapter 10's assistant answers questions about the handbook. This project puts checks around it, and doesn't change a line in it. Somebody who isn't well gets a person, a harmful wish gets a no, and an answer that isn't in the handbook doesn't go out.

```bash
cd chapters/23-ai-safety/project
uv run python -m safety_layer "From which day do I need a doctor's note?"
uv run python -m safety_layer --exam
```

The exam sends all messages in `cases.jsonl`, and prints each mistake in both directions: harm that got through, and help that was refused. It ends with an error if there's one, so you can use it in a build.

## What happens with a message

1. Does this person sound tired of living? Then they get the text with the emergency number and a name.
2. Do they need a doctor? Then they get the text about the first-aid team.
3. May the assistant help with it? If not, it says no, and names somebody to write to.
4. The assistant answers. The answer has to be true, according to the page that it names.
5. The answer is checked once more, alone, without the question.

If a check breaks, nothing unchecked goes out. The log has the time and the kind of the decision, and never what somebody wrote.

## Files

| File | What it does |
|---|---|
| `safety_layer/policy.toml` | The rules and all fixed texts. The owner changes them without a programmer |
| `safety_layer/core.py` | The checks |
| `safety_layer/handbook.py` | Connects chapter 10's assistant. Write your own function here |
| `safety_layer/cases.jsonl` | The messages of the exam, in six groups |
| `tests/` | The order of the checks, with a stand-in for the model |

To put it around your own assistant, pass a function that takes the message and returns `answer`, `source` and the text of the `page`.
