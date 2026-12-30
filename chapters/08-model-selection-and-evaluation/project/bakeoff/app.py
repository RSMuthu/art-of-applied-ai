"""A router: the small model answers if it passed the most similar eval cases."""

import json
import os
from contextlib import asynccontextmanager

import numpy as np
from fastapi import FastAPI
from pydantic import BaseModel, Field

from bakeoff.core import MODELS, ask, embed, path

SMALL = os.getenv("BAKEOFF_SMALL", MODELS[0])
LARGE = os.getenv("BAKEOFF_LARGE", MODELS[-1])


class Router:
    def __init__(self, rows):
        self.ok = np.array([r["ok"] for r in rows])
        self.vectors = embed([r["prompt"] for r in rows])

    def pick(self, prompt, k=3, far=0.6):
        """Small if it passed all k neighbours. Large if unsure, or if it's all new."""
        close = self.vectors @ embed([prompt])[0]
        nearest = np.argsort(-close)[:k]
        known = close[nearest[0]] >= far
        return SMALL if known and self.ok[nearest].all() else LARGE


@asynccontextmanager
async def lifespan(app):
    app.state.router = Router(json.loads(path(SMALL).read_text())["rows"])
    yield


app = FastAPI(title="bakeoff router", lifespan=lifespan)


class Question(BaseModel):
    prompt: str = Field(min_length=1, max_length=4000)


@app.post("/ask")
def answer(question: Question):
    model = app.state.router.pick(question.prompt)
    text, tokens = ask(model, question.prompt)
    return {"model": model, "answer": text, "tokens": tokens}
