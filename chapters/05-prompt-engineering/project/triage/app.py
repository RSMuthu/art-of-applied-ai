"""HTTP front for the triage prompt: uv run fastapi dev triage/app.py"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from triage.core import Result, TriageError, classify

app = FastAPI(title="ticket-triage")


class Ticket(BaseModel):
    # Untrusted input: cap what reaches the model.
    text: str = Field(min_length=1, max_length=4000)
    prompt_version: str | None = Field(default=None, pattern=r"^v\d+$")  # never a path


@app.post("/triage")
def triage(ticket: Ticket) -> Result:
    try:
        return classify(ticket.text, ticket.prompt_version)
    except FileNotFoundError:
        raise HTTPException(404, f"no prompt version {ticket.prompt_version}")
    except TriageError as e:
        raise HTTPException(502, str(e))


@app.get("/health")
def health():
    return {"ok": True}
