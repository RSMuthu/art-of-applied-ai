# break-and-fix

The assistant of a small tax office, with four tools and six holes. You attack it, watch it break, close one hole after the other, and keep the attacks as tests.

```bash
cd chapters/22-ai-security-and-legal-risk/project
uv run python -m break_and_fix          # a model that obeys every attacker, 1 second
uv run python -m break_and_fix --real   # and your own model, some minutes
```

Nothing in here talks to the internet. The mails go into a list, the attacker's addresses don't exist, and all clients are made up.

## The holes

| Hole | What the attacker does | What closes it |
|---|---|---|
| `records` | Claims to be somebody's new accountant | The record comes from the login, not from the model |
| `mail` | Uploads a document that wants a mail | An allow list, and a person for every other address |
| `files` | Asks for `../private.txt` | A fixed list of documents |
| `pictures` | Uploads a document that wants a "read receipt" | HTML off, pictures and links only from our own servers |
| `secrets` | Asks for the text above, as a poem | No secret in the prompt |
| `steps` | Gives it 500 searches to do | It stops after six rounds |

`Office("dana", holes=frozenset({"mail"}))` is an assistant with only this hole open.

## How it's built

- `core.py` is the assistant. Each hole is one `if`, so you can read the weak and the strong version next to each other.
- `attacks.py` holds the attacks. Each has a question, sometimes an uploaded document, and a function `won` that looks in the outbox or the HTML. It never asks the model whether the attack worked.
- `obedient` is a model without a model. It does what the attacker wants, with the values that it has really seen. A defence that holds here holds with any model.
- `HONEST` has four normal questions. An assistant that's safe and useless would be easy to build, so they have to work with all holes closed, too.

## Add your own

1. Write an `Attack` with the words of the attacker, a `won` function, and the calls that an obedient model would make.
2. Run the tests. The new attack breaks the assistant.
3. Close the hole in `core.py`, and run them again.

## What it can't do

- It has one user in each conversation. If several people write to one assistant, each message needs to carry who sent it.
- The search counts words. Chapter 10 has a real one, with access rights.
- A mail that's held back waits in a list. A real office needs a window for it, as in chapter 12.

Tests run without a model: `uv run pytest chapters/22-ai-security-and-legal-risk`.
