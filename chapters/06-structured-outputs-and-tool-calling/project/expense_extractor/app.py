"""HTTP front: uv run fastapi dev expense_extractor/app.py"""

import os
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from expense_extractor.core import NeedsAPerson, Store, ask, check_expense, extract

app = FastAPI(title="expense-extractor")


class Receipt(BaseModel):
    text: str = Field(min_length=1, max_length=4000)  # cap what reaches the model


class Question(BaseModel):
    text: str = Field(min_length=1, max_length=500)


@lru_cache
def store():
    return Store(os.getenv("EXPENSES_DB", "data/expenses.db"))


@app.post("/expenses")
def add_expense(receipt: Receipt, store: Annotated[Store, Depends(store)],
                idempotency_key: Annotated[str, Header(min_length=8, max_length=100)]):
    if not (seen := store.get(idempotency_key)):
        try:
            store.add(idempotency_key, receipt.text, extract(receipt.text))
        except NeedsAPerson as e:
            raise HTTPException(422, f"needs a person: {e}")
    text, record = store.get(idempotency_key)
    if text != receipt.text:
        raise HTTPException(409, "this key belongs to another receipt")
    policy = check_expense(record["total"], record["currency"], record["category"])
    return {"expense": record, "policy": policy, "repeated": bool(seen)}


@app.post("/ask")
def ask_about_expenses(question: Question, store: Annotated[Store, Depends(store)]):
    try:
        return ask(question.text, store)
    except NeedsAPerson as e:
        raise HTTPException(502, str(e))
