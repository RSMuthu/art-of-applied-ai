"""A plan, a fresh reader for each document, an editor, and a person who decides."""

import json
import os
from pathlib import Path

from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langchain.chat_models import init_chat_model
from langchain_core.tools import tool
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command
from pydantic import BaseModel, Field

EDITOR = """You write short reports. Only use the notes that you get.
The report has the answer in the first sentence, and then one line for each document
with the facts that decided about it. Call publish with the whole report. If it's
refused, change the report as you're told, and call publish again."""


class Plan(BaseModel):
    files: list[str] = Field(description="the names of the documents to read")


class Note(BaseModel):
    summary: str = Field(description="what this document says about it, in two or "
                                     "three sentences, with numbers, dates and rules")
    quote: str = Field(description="the sentence that decides, copied word for word")


def model():
    provider, name = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b").split("/", 1)
    limits = ({"num_ctx": 8192, "num_predict": 1000} if provider.startswith("ollama")
              else {"max_tokens": 1000})
    return init_chat_model(name, model_provider=provider.removesuffix("_chat"),
                           temperature=0, **limits)


class Desk:
    """One question, and one folder for everything that belongs to it."""

    def __init__(self, folder, llm=None):
        self.folder, self.llm = Path(folder), llm or model()

    @property
    def job(self):
        return json.loads((self.folder / "job.json").read_text())

    def save(self, **changes):
        job = self.job if (self.folder / "job.json").exists() else {}
        (self.folder / "job.json").write_text(json.dumps(job | changes, indent=2))

    def plan(self, question, documents, outbox):
        """Planning is a call of its own, so no model can forget to do it."""
        names = [path.name for path in sorted(Path(documents).glob("*.md"))]
        plan = self.llm.with_structured_output(Plan).invoke(
            f"{question}\n\nWe have these documents: {', '.join(names)}\n"
            "Which of them do we have to read? If the question compares things, "
            "that's all of them. Don't answer it yet.")
        files = [name for name in names if name in plan.files]
        if not files:
            raise ValueError("the plan doesn't name any of the documents")
        (self.folder / "notes").mkdir(parents=True)
        self.save(question=question, documents=str(Path(documents).resolve()),
                  outbox=str(Path(outbox).resolve()), files=files,
                  skipped=[name for name in names if name not in files])

    def read(self):
        """Yields each name. A note that exists isn't written again after a crash."""
        job = self.job
        for name in job["files"]:
            path = self.folder / "notes" / name
            if not path.exists():
                text = (Path(job["documents"]) / name).read_text()
                path.write_text(self.note(text, job["question"]))
            yield name

    def note(self, text, question, tries=2):
        for _ in range(tries):
            note = self.llm.with_structured_output(Note).invoke(
                f'Somebody asks: "{question}"\nWrite down what this document says '
                f"about it.\n\n{text}")
            if note and " ".join(note.quote.split()) in " ".join(text.split()):
                return f"{note.summary}\n> {note.quote}\n"
        summary = note.summary if note else "nothing"
        return f"{summary}\n(There's no quote for this. Read the document yourself.)\n"

    def agent(self, saver):
        @tool(return_direct=True)
        def publish(report: str) -> str:
            """Publish a report for the whole company. A person decides about it."""
            target = Path(self.job["outbox"]) / f"{self.folder.name}.md"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(report)
            return f"Published as {target.name}."

        ask = {"publish": {"allowed_decisions": ["approve", "reject"]}}
        return create_agent(self.llm, [publish], system_prompt=EDITOR,
                            middleware=[HumanInTheLoopMiddleware(interrupt_on=ask)],
                            checkpointer=saver)

    def edit(self, decision=None):
        """Runs until a person has to decide, and returns the report for them."""
        thread = {"configurable": {"thread_id": "editor"}, "recursion_limit": 30}
        with SqliteSaver.from_conn_string(str(self.folder / "editor.db")) as saver:
            agent = self.agent(saver)
            before = agent.get_state(thread)
            if decision and before.interrupts:
                more = len(before.interrupts[0].value["action_requests"]) - 1
                no = {"type": "reject", "message": "One report is enough."}
                decisions = [decision] + [no] * more  # they've only seen the first one
                agent.invoke(Command(resume={"decisions": decisions}), thread)
            elif not before.values:
                agent.invoke({"messages": [("user", self.notes())]}, thread)
            elif not before.interrupts:  # something has crashed, so go on from there
                agent.invoke(None, thread)
            waits = agent.get_state(thread).interrupts
        if waits:
            return waits[0].value["action_requests"][0]["args"].get("report", "")

    def notes(self):
        notes = "\n\n".join(f"{path.name}:\n{path.read_text()}"
                            for path in sorted((self.folder / "notes").glob("*")))
        return f"{self.job['question']}\n\n{notes}"

    def decide(self, yes, reason=""):
        return self.edit({"type": "approve"} if yes else {
            "type": "reject", "message": f"Not published: {reason}"})
