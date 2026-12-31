# AGENTS.md

This repository has the code of **The Art of Applied AI: A Practical Guide to LLMs, RAG, Agents, and AI System Architecture**, a book. The book quotes these files by path and by line, so a change here can change a page there. Keep file names, and say in the pull request which chapter you touched.

## Layout

```
chapters/NN-slug/
  README.md               what to install, and a list of the snippets
  code/NN_name.py         runnable snippets, numbered in reading order
  code/NN_name.out.txt    output captured from a real run of the snippet
  data/                   data that the snippets share
  project/                example project with its own README and tests
  tests/                  tests for code/
assets/fonts/             the font that chapter 19 draws with
links/first-edition/      the links of the printed book, by number
```

## Commands

```bash
uv sync --all-groups                    # exact versions, from uv.lock
make test                               # offline tests
make test-llm                           # tests that call the local model
make outputs CH=05                      # re-run snippets, refresh *.out.txt
```

## Models

Code never names a model without a variable. Write the default into the code, as in `os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")`, so that every snippet runs without a `.env` file. All model calls go through LiteLLM, except where a snippet shows the raw request.

## Rules

- Nobody types outputs by hand. Every `*.out.txt` comes from `make outputs`.
- Code lines have at most 88 characters. Prompt text inside a string may be longer.
- A snippet teaches one idea, in under 60 lines if possible. A reader should be able to copy one file and run it.
- Use the standard library or an installed dependency before you add one. A new one goes into a group: `uv add --group <group> <package>`.
- Mark deliberate shortcuts with `# ponytail:`, and name the limit and the way out: `# ponytail: in-memory list, swap for Qdrant past ~100k chunks`.
- Never simplify away input validation, the handling of secrets, or security controls. Readers copy this code into production.
- Each piece of logic that could break has a small test. Tests that need Ollama are marked `@pytest.mark.llm`.
- The numbers in `links/` are printed in the book. Correct a title or an address there, and never a number. The tag `first-edition` marks the code that the printed book quotes, so it stays where it is.
- Never commit `.env`, downloaded datasets or model weights.
