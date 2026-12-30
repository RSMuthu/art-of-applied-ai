"""Keys, budgets, seats and a second model. Everything between an app and a model."""

import asyncio
import hashlib
import logging
import os
import secrets
import sqlite3
import time
import tomllib
from collections import OrderedDict, defaultdict, deque
from datetime import UTC, datetime
from pathlib import Path

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402
import openai  # noqa: E402  LiteLLM's errors are children of these

HERE = Path(__file__).parents[1]
CONFIG = tomllib.loads((HERE / "gateway.toml").read_text())
MODELS, LIMITS = CONFIG["models"], CONFIG["limits"]
log = logging.getLogger("ai_gateway")


class Refused(Exception):
    """The answer is no. `status` is for the app, the text is for its developer."""

    def __init__(self, status, text):
        super().__init__(text)
        self.status = status


class Ledger:
    """Who may ask, and what they've spent this month. The keys are stored as hashes."""

    def __init__(self, path):
        self.db = sqlite3.connect(path, isolation_level=None, check_same_thread=False)
        self.db.execute("CREATE TABLE IF NOT EXISTS keys "
                        "(hash TEXT PRIMARY KEY, name TEXT UNIQUE, budget REAL)")
        self.db.execute("CREATE TABLE IF NOT EXISTS spent (name TEXT, month TEXT, "
                        "dollars REAL, PRIMARY KEY (name, month))")

    def new_key(self, name, budget):
        """The key is shown once. After that, nobody can read it, and neither can we."""
        key = "sk-" + secrets.token_urlsafe(32)
        self.db.execute("INSERT INTO keys VALUES (?, ?, ?)",
                        (digest(key), name, budget))
        return key

    def owner(self, key):
        row = self.db.execute("SELECT name FROM keys WHERE hash = ?", (digest(key),))
        found = row.fetchone()
        if not found:
            raise Refused(401, "We don't know this key.")
        return found[0]

    def reserve(self, name, dollars):
        """Takes the money before the call, so ten calls at once can't overspend."""
        month = f"{datetime.now(UTC):%Y-%m}"
        self.db.execute("INSERT OR IGNORE INTO spent VALUES (?, ?, 0)", (name, month))
        done = self.db.execute(
            "UPDATE spent SET dollars = dollars + ?1 WHERE name = ?2 AND month = ?3 "
            "AND dollars + ?1 <= (SELECT budget FROM keys WHERE name = ?2)",
            (dollars, name, month))
        if not done.rowcount:
            raise Refused(429, "The budget of this key is used up until next month.")
        return month

    def give_back(self, name, month, dollars):
        self.db.execute("UPDATE spent SET dollars = dollars - ? WHERE name = ? AND "
                        "month = ?", (dollars, name, month))


def digest(key):
    return hashlib.sha256(key.encode()).hexdigest()


class Door:
    """So many seats, and a line in front of them that can't grow forever."""

    def __init__(self, seats, line):
        self.seats, self.most = asyncio.Semaphore(seats), line
        self.waiting = self.running = 0

    async def __aenter__(self):
        if self.waiting >= self.most:
            raise Refused(503, "Too many people are waiting. Try again in 10 seconds.")
        self.waiting += 1
        try:
            await self.seats.acquire()
        finally:
            self.waiting -= 1
        self.running += 1

    async def __aexit__(self, *_):
        self.running -= 1
        self.seats.release()


class Pace:
    """At most so many questions in a minute, for each key."""

    def __init__(self, per_minute):
        self.most, self.asked = per_minute, defaultdict(deque)

    def check(self, name):
        now, asked = time.monotonic(), self.asked[name]
        while asked and asked[0] < now - 60:
            asked.popleft()
        if len(asked) >= self.most:
            raise Refused(429, "That's more than this key may ask in a minute.")
        asked.append(now)


class Same:
    """The same question from the same key gets the same answer, for ten minutes."""

    def __init__(self, most=1000, seconds=600):
        self.most, self.seconds, self.kept = most, seconds, OrderedDict()

    def get(self, key):
        at, value = self.kept.get(key, (0, None))
        return value if time.monotonic() - at < self.seconds and value else None

    def put(self, key, value):
        self.kept[key] = time.monotonic(), value
        if len(self.kept) > self.most:
            self.kept.popitem(last=False)


async def write(models, messages, **more):
    """The first model that begins gets the job. After its first word, we stay."""
    for model in models:
        local = {"num_ctx": 8192} if model.startswith("ollama") else {}
        try:
            async with asyncio.timeout(LIMITS["first_word"]):
                parts = aiter(await litellm.acompletion(
                    model=model, messages=messages, stream=True, timeout=300,
                    stream_options={"include_usage": True}, **more, **local))
                part = await anext(parts)
        except openai.BadRequestError as error:  # the next one wouldn't like it either
            raise Refused(400, "The model can't work with this request.") from error
        except (openai.APIError, TimeoutError, StopAsyncIteration) as error:
            log.warning("%s doesn't answer: %s", model, type(error).__name__)
            continue
        yield model, part
        try:
            async for part in parts:
                yield model, part
        except openai.APIError as error:
            raise Refused(502, "The model stopped in the middle. Ask again.") from error
        return
    raise Refused(502, "None of our models answers at the moment.")


def cost(name, read, written):
    return (read * MODELS[name]["input"] + written * MODELS[name]["output"]) / 1e6
