"""The web service. It says "got it" at once, and works afterwards."""

import asyncio
import hmac
import os
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from triage_ops import release

from support_copilot.desk import Desk

SEATS = int(os.getenv("COPILOT_SEATS", "2"))  # tickets at the same time


@asynccontextmanager
async def lifespan(app):
    async with Desk() as app.state.desk:
        app.state.line = asyncio.Queue()
        for row in app.state.desk.store.rows(  # what was open when we went down
                "SELECT number FROM tickets WHERE status = 'new' ORDER BY number"):
            app.state.line.put_nowait(row["number"])
        workers = [asyncio.create_task(job) for job in (
            *(worker(app) for _ in range(SEATS)), after_a_break(app))]
        yield
        for task in workers:
            task.cancel()


async def worker(app):
    while True:
        await app.state.desk.work(await app.state.line.get())


async def after_a_break(app):
    while True:
        await asyncio.sleep(60)
        await app.state.desk.again()


def needs(name):
    """The key has to be the one in the environment. No key there means no entry."""
    def check(x_key: Annotated[str, Header()] = ""):
        right = os.getenv(name, "")
        if not right or not hmac.compare_digest(x_key.encode(), right.encode()):
            raise HTTPException(401, "wrong key")
    return Depends(check)


class New(BaseModel):
    sender: str = Field(pattern=r"^[^@\s]+@[^@\s]+$", max_length=200)
    text: str = Field(min_length=1, max_length=5000)


class Decision(BaseModel):
    who: str = Field(min_length=1, max_length=100)
    answer: str = Field(max_length=5000)  # empty: no answer, only close it


class Switch(BaseModel):
    who: str = Field(min_length=1, max_length=100)
    why: str = Field(min_length=1, max_length=500)
    alone: int | None = Field(None, ge=0, le=100)
    mode: str | None = None


app = FastAPI(title="Tallybook support copilot", lifespan=lifespan)


@app.post("/tickets", status_code=202, dependencies=[needs("MAIL_KEY")])
async def new(ticket: New):  # async, because the queue belongs to the event loop
    number = app.state.desk.store.add(ticket.sender, ticket.text)
    app.state.line.put_nowait(number)
    return {"number": number}


@app.get("/tickets/{number}", dependencies=[needs("SUPPORT_KEY")])
def one(number: int):
    try:
        ticket = app.state.desk.store.ticket(number)
    except LookupError as error:
        raise HTTPException(404, str(error)) from error
    return ticket | {"history": app.state.desk.store.rows(
        "SELECT at, who, what FROM history WHERE number = ? ORDER BY at", number)}


@app.get("/waiting", dependencies=[needs("SUPPORT_KEY")])
def waiting():
    return app.state.desk.store.rows(
        "SELECT number, category, urgency, why, text, draft, source FROM tickets "
        "WHERE status = 'waiting' ORDER BY urgency != 'high', number")


@app.post("/tickets/{number}/decision", dependencies=[needs("SUPPORT_KEY")])
async def decide(number: int, choice: Decision):
    try:
        return await app.state.desk.decide(number, choice.who, choice.answer)
    except LookupError as error:
        raise HTTPException(404, str(error)) from error
    except ValueError as error:
        raise HTTPException(409, str(error)) from error


@app.post("/switch", dependencies=[needs("ADMIN_KEY")])
def switch(new: Switch):
    changes = new.model_dump(exclude={"who", "why"}, exclude_none=True)
    try:
        return release.change(new.who, new.why, **changes)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
