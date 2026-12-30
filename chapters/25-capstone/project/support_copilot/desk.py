"""Puts the parts together: the files, the graph, and what the app may ask for."""

import asyncio
import os
from pathlib import Path

from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.types import Command
from policy_qa.core import Index
from triage_ops import release, tracing
from triage_ops.store import Store as Numbers

from support_copilot import graph, steps
from support_copilot.store import Store

HERE = Path(__file__).resolve().parents[1]
BROKEN = "the copilot is broken"
TRIES = 3  # after that, the ticket itself is the problem, and people have it anyway


class Desk:
    """`async with Desk() as desk:` and it's open."""

    def __init__(self, data=None, pages=None):
        data = Path(data or os.getenv("COPILOT_DATA", HERE / "data"))
        data.mkdir(parents=True, exist_ok=True)
        release.FILE = data / "release.json"  # the switch
        self.store = Store(data / "desk.db")
        self.numbers = Numbers(data / "numbers.db")
        self.index = Index(Path(pages or os.getenv("COPILOT_HELP", HERE / "help")))
        self.saver = AsyncSqliteSaver.from_conn_string(str(data / "steps.db"))
        tracing.start()

    async def __aenter__(self):
        self.graph = graph.build(self.store, self.index,
                                 await self.saver.__aenter__(), self.numbers)
        return self

    async def __aexit__(self, *error):
        await self.saver.__aexit__(*error)

    @staticmethod
    def thread(number):
        return {"configurable": {"thread_id": str(number)}}

    async def work(self, number):
        """Runs until the ticket is answered, or waits for a person. If something
        breaks, a person gets the ticket without a draft. It's never lost."""
        try:
            state = await self.graph.aget_state(self.thread(number))
            start = None if state.values else {"number": number}  # go on, or begin
            await self.graph.ainvoke(start, self.thread(number))
        except Exception as error:
            while isinstance(error, ExceptionGroup):  # a wrapper that says nothing
                error = error.exceptions[0]
            self.store.change(number, "copilot", f"broken: {error or repr(error)}"[:80],
                              status="waiting", why=BROKEN)
        return self.store.ticket(number)

    async def again(self):
        """After a break: a draft for each ticket that has none and still waits.
        Each one goes on at the step that failed, but not for ever."""
        if not await asyncio.to_thread(steps.awake):
            return
        for row in self.store.rows(
                "SELECT number FROM tickets t WHERE why = ? AND status = 'waiting' AND "
                "(SELECT count(*) FROM history h WHERE h.number = t.number AND "
                "h.what LIKE 'broken%') < ? ORDER BY number", BROKEN, TRIES):
            await self.work(row["number"])

    async def decide(self, number, who, answer):
        """A person sends the draft, their own text, or nothing at all."""
        ticket = self.store.ticket(number)
        if ticket["status"] != "waiting":
            raise ValueError(f"Ticket {number} isn't waiting, it's {ticket['status']}.")
        state = await self.graph.aget_state(self.thread(number))
        if state.interrupts:
            await self.graph.ainvoke(
                Command(resume={"who": who, "answer": answer}), self.thread(number))
        else:  # it has never got as far as a draft
            done = "answered" if answer else "closed"
            self.store.change(number, who, done, status=done, answer=answer,
                              done=self.store.now())
        return self.store.ticket(number)
