# fix-until-green

You give it a Python program with failing tests. It repairs one function after the other until every test passes, or until it's stuck.

```bash
cd chapters/14-loop-engineering/project
cp -R example /tmp/shop
uv run python -m until_green /tmp/shop
```

**It runs code that a model wrote, with your rights.** It gets no keys from your environment and has a time limit, and nothing more holds it back. For anything but the example, start the whole thing in a container without a network.

## How a round works

1. Take the failing test that was tried least often, and find our function in its traceback.
2. Show the model that function, the failure, and one line about its last try.
3. Put the answer into the file. Put our own copy of the tests back, and run all of them.
4. Fewer failures, and no new ones? Keep it. Otherwise the old file comes back.

It stops when everything is green, after 40,000 tokens, after 4 rounds without progress, or after 20 rounds. The exit code is 0 only for green.

## Files

| File | What it does |
|---|---|
| `until_green/loop.py` | The loop, the test run, and the copy of the tests |
| `until_green/__main__.py` | The command, and the model through LiteLLM |
| `example/` | A small program with six bugs, and 11 tests |
| `shop.out.txt` | What the command above printed for us |
| `tests/` | The loop with a stand-in for the model: good repairs, bad ones, and one that tries to change the tests |

Each run writes `until-green.jsonl` into the folder, one line for each round.

## Settings

| Variable | Default | Meaning |
|---|---|---|
| `COURSE_MODEL` | `ollama_chat/llama3.1:8b` | The model that writes the repairs |

## What it can't do

- It repairs functions at the top level of a file. Methods, and bugs that need two changes at once, are out of its reach.
- Green means that the tests pass. Read the changes before you merge them.
- A model can write a function that only knows the values from the tests. Keep a few cases that it never sees.
