# due-diligence-crew

You give it a folder of documents about a company, and a question. It answers in about 180 words, with the source of every fact, and it tells you where the sources contradict each other.

```bash
cd chapters/17-multi-agent-systems/project
uv run python -m due_diligence documents "Should we buy Paju Trailers, and what are the risks?"
```

`documents/` holds twelve documents about a company that doesn't exist. One of them has two wrong numbers in it.
`paju.out.txt` is the report from one of our runs. Yours will use other words, and it may leave out other facts.

## Who does what

1. **The lead** reads the titles and writes a brief for each worker. The program makes sure that every document has exactly one reader, even if the lead has forgotten one.
2. **The workers** read at the same time, one call for each document. Each fact comes with the words that prove it. If the words aren't in the document, the fact is dropped.
3. **The critic** turns each fact with a number into a question, and asks the two other documents that fit best. It never shows them the fact. If the answer has another number and a real quote, both versions go into the report.
4. **The lead** writes the answer and names a source for each sentence. Sentences with a number and no source go back once. What's still open after that is listed at the end, and so are the facts that the answer never mentions.

All of them share one budget. When it's used up, everything stops with an error that says who has spent what.

## Settings

| Setting | Default | Meaning |
|---|---|---|
| `COURSE_MODEL` | `ollama_chat/llama3.1:8b` | The model for all agents |
| `--workers` | 3 | How many read at the same time |
| `--budget` | 80,000 | Tokens for the whole crew |

Ollama answers one request after the other by default. With `OLLAMA_NUM_PARALLEL=3 ollama serve`, three workers really work at the same time.

## What it can't do

- It reads `.md` files, and each has to fit into one context.
- The critic only compares numbers. It finds a contradiction only if the words are similar. "Turnover" and "sales" don't look alike to it. Embeddings from chapter 9 would help.
- A quote proves that the words are there. Whether they support the claim is for you to read, and the report puts both next to each other.
- It doesn't replace a lawyer or an accountant. It leads you to the pages that you have to read yourself.

Tests run without a model: `uv run pytest chapters/17-multi-agent-systems`.
