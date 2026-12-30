"""A chat that remembers: rules, summary, recent turns and facts, within a budget."""

import json
import os
import re
import sqlite3
import threading
from pathlib import Path
from typing import Literal

# Skip LiteLLM's price-list download at import.
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402
from pydantic import BaseModel, ValidationError  # noqa: E402

RULES = "You are an invoicing assistant. If you don't know something, say so."
HISTORY = int(os.getenv("CHAT_HISTORY_TOKENS", "600"))  # word for word, then summarize
KEYS = Literal["name", "city", "answer_style", "client", "payment_terms", "reminders",
               "tax_number", "nothing"]
# ponytail: one note per message, so a second fact in it gets lost. We tried a list,
# and llama3.1:8b filled it with the examples. A larger model can return several.
NOTE_PROMPT = """Decide what to store about the user of an invoicing assistant.
Store lasting facts and wishes. A single invoice or a question is not a lasting fact.
key is what the fact is about, or "nothing". fact is one short sentence.

Hi, I'm Lee! -> {"key": "name", "fact": "The user is Lee."}
I live in Ghent now. -> {"key": "city", "fact": "The user lives in Ghent."}
Please write to me in French. -> {"key": "answer_style", "fact": "Answer in French."}
Invoice 12 to Moss for 80 euros. -> {"key": "nothing", "fact": ""}
Remind Moss about invoice 9, please. -> {"key": "nothing", "fact": ""}

Message: """


class Note(BaseModel):
    key: KEYS
    fact: str


def complete(messages, max_tokens, **options):
    reply = litellm.completion(
        model=os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b"), messages=messages,
        temperature=0, max_tokens=max_tokens, timeout=120, num_ctx=8192, **options)
    return reply.choices[0].message.content, reply.usage


def size(text):
    # ponytail: 4 characters a token, right for English prose. Use a tokenizer for more.
    return len(text) // 4 + 1


class Store:
    def __init__(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        # ponytail: one connection, one thread at a time. Postgres for two servers
        self.lock = threading.Lock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS turns
                (id INTEGER PRIMARY KEY, user TEXT, asked TEXT, answered TEXT, seen TEXT);
            CREATE TABLE IF NOT EXISTS facts
                (user TEXT, key TEXT, fact TEXT, turn INTEGER, PRIMARY KEY (user, key));
            CREATE TABLE IF NOT EXISTS summaries
                (user TEXT PRIMARY KEY, text TEXT, up_to INTEGER);""")

    def query(self, sql, *values):
        with self.lock, self.db:
            return self.db.execute(sql, values).fetchall()

    def turns(self, user, after=0):
        return self.query("SELECT id, asked, answered FROM turns "
                          "WHERE user = ? AND id > ? ORDER BY id", user, after)

    def facts(self, user):
        return dict(self.query("SELECT key, fact FROM facts WHERE user = ? ORDER BY key",
                               user))

    def summary(self, user):
        found = self.query("SELECT text, up_to FROM summaries WHERE user = ?", user)
        return found[0] if found else ("", 0)

    def forget(self, user):
        """Everything, also the summary and the windows that quote the facts."""
        for table in ("turns", "facts", "summaries"):
            self.query(f"DELETE FROM {table} WHERE user = ?", user)


def window(store, user, question):
    """What stays the same comes first, so that the server can reuse its cache."""
    summary, up_to = store.summary(user)
    system = RULES + (f"\n\nEarlier in this chat: {summary}" if summary else "")
    messages = [{"role": "system", "content": system}]
    for _, asked, answered in store.turns(user, up_to):
        messages += [{"role": "user", "content": asked},
                     {"role": "assistant", "content": answered}]
    facts = "\n".join(store.facts(user).values())
    notes = f"(What you know about me:\n{facts})\n\n" if facts else ""
    return messages + [{"role": "user", "content": notes + question}]


def invented(fact, message):
    """Names and numbers in the note that the user never said."""
    words = re.findall(r"(?<!^)\b[A-Z0-9]\w*", fact)
    return [w for w in words if w.lower() not in message.lower()]


def learn(store, user, text, turn):
    """One fact per key. A new one replaces the old one."""
    reply, _ = complete([{"role": "user", "content": NOTE_PROMPT + text}], 80,
                        response_format=Note)
    try:
        note = Note.model_validate_json(reply)
    except ValidationError:
        return  # a missed fact is better than a broken one
    if note.key != "nothing" and note.fact and not invented(note.fact, text):
        store.query("INSERT OR REPLACE INTO facts VALUES (?, ?, ?, ?)",
                    user, note.key, note.fact, turn)


def compact(store, user):
    """Too much history: summarize the older half, from the turns and not from the
    last summary, so that mistakes don't pile up."""
    _, up_to = store.summary(user)
    recent = store.turns(user, up_to)
    if sum(size(asked + answered) for _, asked, answered in recent) <= HISTORY:
        return
    up_to = recent[len(recent) // 2][0]
    # ponytail: reads all old turns, summarize in parts once they pass the window
    old = "\n".join(f"User: {asked}\nAssistant: {answered}"
                    for id, asked, answered in store.turns(user) if id <= up_to)
    text, _ = complete([{"role": "user", "content": "Summarize this chat for the "
                         f"assistant who takes over. At most 80 words.\n\n{old}"}], 160)
    store.query("INSERT OR REPLACE INTO summaries VALUES (?, ?, ?)", user, text, up_to)


def chat(store, user, text):
    messages = window(store, user, text)
    answer, usage = complete(messages, 300)
    store.query("INSERT INTO turns (user, asked, answered, seen) VALUES (?, ?, ?, ?)",
                user, text, answer, json.dumps(messages))
    turn = store.query("SELECT max(id) FROM turns WHERE user = ?", user)[0][0]
    learn(store, user, text, turn)
    compact(store, user)
    return {"id": turn, "answer": answer, "prompt_tokens": usage.prompt_tokens}
