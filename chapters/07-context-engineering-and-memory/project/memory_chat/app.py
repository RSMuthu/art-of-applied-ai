"""HTTP front: uv run fastapi dev memory_chat/app.py"""

import json
import os
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from memory_chat.core import Store
from memory_chat.core import chat as answer

app = FastAPI(title="memory-chat")
# Your login has to set this header. Never let a browser choose it: whoever controls
# it reads that user's memory.
User = Annotated[str, Header(alias="X-User", min_length=1, max_length=100)]


@lru_cache
def store():
    return Store(os.getenv("CHAT_DB", "data/chat.db"))


Memory = Annotated[Store, Depends(store)]


class Message(BaseModel):
    text: str = Field(min_length=1, max_length=4000)


@app.post("/chat")
def chat(message: Message, user: User, store: Memory):
    return answer(store, user, message.text)


@app.get("/memory")
def memory(user: User, store: Memory):
    return {"facts": store.facts(user), "summary": store.summary(user)[0]}


@app.delete("/memory")
def forget(user: User, store: Memory):
    store.forget(user)
    return {"forgotten": True}


@app.get("/debug/{turn}")
def debug(turn: int, user: User, store: Memory):
    """Exactly what the model saw before it gave this answer."""
    seen = store.query("SELECT seen FROM turns WHERE id = ? AND user = ?", turn, user)
    if not seen:
        raise HTTPException(404, "no such reply")
    return json.loads(seen[0][0])
