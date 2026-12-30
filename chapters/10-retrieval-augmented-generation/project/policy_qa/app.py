"""uv run fastapi dev policy_qa/app.py"""

from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from policy_qa.core import Index, answer

# ponytail: stands in for your login. Take the groups from its token, never from the
# request itself, or everybody can say that they belong to the board.
USERS = {"ana": {"all"}, "ben": {"all", "managers"}, "hana": {"all", "hr"},
         "olga": {"all", "managers", "hr", "board"}}


@asynccontextmanager
async def lifespan(app):
    app.state.index = Index()
    app.state.index.refresh()
    yield


app = FastAPI(title="policy-qa", lifespan=lifespan)


def groups(x_user: Annotated[str, Header()]):
    if x_user not in USERS:
        raise HTTPException(401, "Unknown user")
    return USERS[x_user]


class Question(BaseModel):
    question: str = Field(min_length=2, max_length=1000)
    history: list[Annotated[str, Field(max_length=2000)]] = Field([], max_length=20)


@app.post("/ask")
def ask(body: Question, may_read: Annotated[set, Depends(groups)]):
    return answer(app.state.index, body.question, may_read, body.history)
