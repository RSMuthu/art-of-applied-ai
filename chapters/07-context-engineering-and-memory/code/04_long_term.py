"""Long-term memory in SQLite: store, find by meaning, update and forget."""

import json
import os
import sqlite3

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402
import numpy as np  # noqa: E402

EMBED = os.getenv("COURSE_EMBED", "ollama/nomic-embed-text")
db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE facts (user TEXT, key TEXT, text TEXT, vector TEXT, "
           "PRIMARY KEY (user, key))")


def embed(text, kind):
    """nomic-embed-text wants to know whether it reads a document or a query."""
    reply = litellm.embedding(model=EMBED, input=[f"search_{kind}: {text}"], timeout=60)
    vector = np.array(reply.data[0]["embedding"])
    return vector / np.linalg.norm(vector)


def remember(user, key, text):
    """The same key replaces the old fact, so two versions never sit side by side."""
    with db:
        db.execute("INSERT OR REPLACE INTO facts VALUES (?, ?, ?, ?)",
                   (user, key, text, json.dumps(embed(text, "document").tolist())))


def recall(user, question, k=2):
    # ponytail: compares with every fact, fine up to some 10,000 per user (chapter 9)
    rows = db.execute("SELECT text, vector FROM facts WHERE user = ?", (user,))
    query = embed(question, "query")
    scored = [(float(query @ np.array(json.loads(v))), text) for text, v in rows]
    return sorted(scored, reverse=True)[:k]


def forget(user, key="%"):
    with db:
        return db.execute("DELETE FROM facts WHERE user = ? AND key LIKE ?",
                          (user, key)).rowcount


if __name__ == "__main__":
    remember("priya", "city", "Priya's studio is in Leeds.")
    remember("priya", "terms", "Payment terms are 30 days.")
    remember("priya", "reminders", "Send reminders by email, never by phone.")
    remember("priya", "contact", "The contact at Northwind is Tom Baker.")
    remember("sam", "terms", "Payment terms are 60 days.")

    def show(question, user="priya"):
        print(f"{user}: {question}")
        for score, text in recall(user, question):
            print(f"  {score:.2f}  {text}")

    show("When does a client have to pay?")
    show("Can I call them about the late invoice?")
    remember("priya", "terms", "Payment terms are 14 days.")
    print("-- the terms change --")
    show("When does a client have to pay?")
    print("-- forget Priya:", forget("priya"), "facts deleted --")
    show("When does a client have to pay?")
    show("When does a client have to pay?", "sam")
