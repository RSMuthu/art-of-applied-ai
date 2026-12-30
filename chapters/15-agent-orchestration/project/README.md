# research-desk

You ask a question over a folder of documents. A plan names the documents to read, a fresh reader writes a note about each one, an editor writes a report from the notes, and nothing gets published before a person has said yes.

```bash
cd chapters/15-agent-orchestration/project
uv run python -m research_desk ask houses \
  "May a dog come along in June, and what does the weekend cost with the cleaning?"
```

It reads, writes the report, and stops with a question. Answer it now or tomorrow:

```bash
uv run python -m research_desk decide 20261224-101500 yes
uv run python -m research_desk decide 20261224-101500 no "the price of the cleaning is missing"
```

After a crash, or if you've closed the laptop, go on where it stopped:

```bash
uv run python -m research_desk resume 20261224-101500
```

## What's in a job

Each question gets a folder in `jobs/`:

| File | What it holds |
|---|---|
| `job.json` | The question, the plan, and the documents that the plan left out. The program names them above each question to you |
| `notes/` | One note for each document, with a sentence copied from it |
| `editor.db` | The checkpoints of the editor, so that it can wait for days |

## Five decisions in the code

- **The plan is a call of its own.** An agent with a todo tool may forget to use it, and a small one does. A call that returns a plan can't forget.
- **Every reader gets the whole question.** The plan only names the documents. When it could also say what to look for, our small model lost half of the question on the way.
- **A quote has to be in the document.** The program looks for it. If it isn't there after two tries, the note says so.
- **What you've read is what gets published.** The whole report is the argument of the call that you approve. So there's no file that could change between your yes and the publishing.
- **The editor has one tool.** It can call `publish`, and nothing else. In our first version it was a deep agent with a folder, and our small model spent all its steps on opening documents that it couldn't reach.

## Settings

| Variable | Default | Meaning |
|---|---|---|
| `COURSE_MODEL` | `ollama_chat/llama3.1:8b` | The model for all steps. For another provider, install its LangChain package |

## What it can't do

- It reads `.md` files, and each of them has to fit into one context with room to spare. For longer ones, cut them first (chapter 10).
- The person at the keyboard is the person who may publish. On a server, check who's asking.
- A quote proves that the sentence is there. It doesn't prove that the note understood it.
- The editor can mix up two notes. Ours once gave the castle the price of the boathouse. Read the numbers before you say yes.

Tests run without a model: `uv run pytest chapters/15-agent-orchestration`.
