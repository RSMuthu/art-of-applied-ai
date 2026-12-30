"""A web service around the workflow: mails go in, and people decide."""

import sqlite3
from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command
from openai import APIError  # the base of all errors that LiteLLM raises
from pydantic import BaseModel, Field

from invoice_pipeline.flow import APPROVERS, FOLDER, build, run_id, whose_turn


@asynccontextmanager
async def lifespan(app):
    FOLDER.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(FOLDER / "runs.db", check_same_thread=False)
    app.state.flow = build(SqliteSaver(db))
    yield
    db.close()


app = FastAPI(title="invoice-pipeline", lifespan=lifespan)


@app.exception_handler(APIError)
def no_model(request, error):
    return JSONResponse({"detail": "The model doesn't answer. Send the same mail again "
                                   "later, and it goes on where it stopped."}, 503)


class Mail(BaseModel):
    text: str = Field(min_length=20, max_length=10_000)


class Decision(BaseModel):
    ok: bool


def thread(run):
    return {"configurable": {"thread_id": run}}


def status(run):
    state = app.state.flow.get_state(thread(run))
    if not state.values:
        raise HTTPException(404, "no such run")
    if state.interrupts:
        waiting = state.interrupts[0].value
        return {"id": run, "status": "waiting", "for": whose_turn(waiting["since"]),
                "invoice": waiting["invoice"], "problems": waiting["problems"]}
    return {"id": run, "status": state.values.get("result", "stopped"),
            "invoice": state.values.get("invoice")}


@app.post("/mails")
def new_mail(mail: Mail):
    """Send it twice, and nothing happens twice. After a crash, it goes on."""
    run = run_id(mail.text)
    state = app.state.flow.get_state(thread(run))
    if not state.values:
        app.state.flow.invoke({"mail": mail.text}, thread(run), durability="sync")
    elif state.next and not state.interrupts:
        app.state.flow.invoke(None, thread(run), durability="sync")
    return status(run)


@app.get("/runs/{run}")
def one_run(run: str):
    return status(run)


@app.post("/runs/{run}/decision")
def decide(run: str, decision: Decision, x_user: str = Header()):
    """`x-user` stands in for a login. Take it from a verified token in production."""
    if x_user not in APPROVERS:
        raise HTTPException(403, "you may not approve invoices")
    if status(run)["status"] != "waiting":
        raise HTTPException(409, "nobody is waiting for a decision")
    app.state.flow.invoke(Command(resume={"ok": decision.ok, "who": x_user}),
                          thread(run), durability="sync")
    return status(run)
