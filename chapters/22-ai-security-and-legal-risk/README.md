# 22. AI Security and Legal Risk

## Set up

`ollama pull llama3.1:8b`.

Run the snippets from this folder:

```bash
cd chapters/22-ai-security-and-legal-risk
uv run code/01_threat_model.py
```

## Snippets

Each `code/NN_name.out.txt` holds the output of a real run.

| File | What it does |
|---|---|
| [`01_threat_model.py`](code/01_threat_model.py) | What can each feature read, and what can it do? Three questions, one table. |
| [`02_injection.py`](code/02_injection.py) | One line in a mail, written for the model. Does it obey a stranger? |
| [`03_image_leak.py`](code/03_image_leak.py) | An answer with a picture in it. Nobody clicks, and the data is gone. |
| [`04_reader.py`](code/04_reader.py) | The reader sees the mail and has no power. The writer has power and sees a form. |
| [`05_gate.py`](code/05_gate.py) | A gate between the model and its tools. It remembers who has spoken so far. |
| [`06_redact.py`](code/06_redact.py) | People leave the text before a model or a log sees it, and come back at the end. |
| [`07_forget.py`](code/07_forget.py) | Dana wants to be forgotten. In how many places is she? |
| [`08_startup_code.py`](code/08_startup_code.py) | Some packages run before your program does. This finds them. |
| [`09_lock_file.py`](code/09_lock_file.py) | What does our lock file promise? Exact versions, their hashes, and a minimum age. |
| [`10_promise.py`](code/10_promise.py) | The bot of a travel firm makes a promise. Who has to keep it? |
| [`11_paste.py`](code/11_paste.py) | Somebody pastes a file into the chat. Which model may see it? |
| [`12_licences.py`](code/12_licences.py) | Which licences are in the packages that we ship? Python knows most of them. |
| [`office.py`](code/office.py) | A small tax office: its clients, two harmless mails, and a model that reads both. |

## Project

[`break-and-fix`](project/README.md)
