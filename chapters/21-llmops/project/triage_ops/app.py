"""uv run fastapi dev triage_ops/app.py, with SUPPORT_KEY and ADMIN_KEY set."""

import os
import secrets
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from triage.core import Labels

from triage_ops import labels, release, tracing, watch
from triage_ops.store import Store

app, store = FastAPI(title="triage-ops"), Store(os.getenv("TRIAGE_DB", "triage.db"))
tracing.start()
tracing.instrument()


def needs(name):
    """The key has to be in the environment. Without one, the door stays shut."""
    def check(x_key: Annotated[str, Header()] = ""):
        key = os.getenv(name, "")
        if not key or not secrets.compare_digest(x_key.encode(), key.encode()):
            raise HTTPException(401, "wrong key")
    return Depends(check)


class Ticket(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    customer: str = Field(pattern=r"^[a-z0-9-]{1,40}$")


class Switch(BaseModel):
    who: str = Field(min_length=2, max_length=40)
    why: str = Field(min_length=5, max_length=300)
    mode: Literal["model", "rules", "off"] | None = None
    canary: str | None = Field(default=None, pattern=r"^v\d+$")
    percent: int | None = Field(default=None, ge=0, le=100)


@app.post("/tickets", dependencies=[needs("SUPPORT_KEY")])
def ticket(new: Ticket):
    return labels.label(new.text, new.customer, store)


@app.post("/tickets/{name}/labels", dependencies=[needs("SUPPORT_KEY")])
def correct(name: str, right: Labels):
    if not store.correct(name, right.category, right.urgency):
        raise HTTPException(404, "no such ticket")
    return {"release": watch.look(store)}


@app.post("/switch", dependencies=[needs("ADMIN_KEY")])
def switch(new: Switch):
    return release.change(**new.model_dump(exclude_none=True))


@app.get("/report", dependencies=[needs("SUPPORT_KEY")])
def report():
    return watch.report(store)
