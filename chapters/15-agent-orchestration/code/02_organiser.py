"""An organiser by hand: a plan, a fresh reader for each house, and notes on disk."""

import sys
import tempfile
from pathlib import Path

from pydantic import BaseModel, Field

sys.path.insert(0, str(Path(__file__).parent))
from trip import HOUSES, WISHES, model  # noqa: E402


class Todo(BaseModel):
    file: str
    find: str = Field(description="what the reader should find out in this file")


class Plan(BaseModel):
    todos: list[Todo]


def ask(prompt):
    reply = model().invoke(prompt)
    return reply.text.strip(), reply.usage_metadata["input_tokens"]


def make_plan(wishes):
    files = [path.name for path in sorted(HOUSES.glob("*.md"))]
    plan = model().with_structured_output(Plan).invoke(
        f"{wishes}\n\nThere's one listing for each house: {', '.join(files)}\n"
        "Make a plan, with one todo for each file. Don't answer the question yet.")
    return [todo for todo in plan.todos if todo.file in files]  # it could be any path


def read(todo, folder):
    note, size = ask(
        f"{(HOUSES / todo.file).read_text()}\n\nWrite a note of at most 60 words for a "
        f"friend who hasn't seen this listing. Our wishes: {WISHES}\n"
        f"Your part: {todo.find}")
    (folder / todo.file).write_text(note)
    print(f"  [x] {todo.file:17} read {size} tokens, wrote {len(note.split())} words")


def answer(wishes, folder):
    notes = "\n\n".join(f"{p.stem}: {p.read_text()}" for p in sorted(folder.glob("*")))
    return ask(f"{notes}\n\n{wishes}\nWrite one line for each house: its name, yes or "
               "no, and the reason in at most eight words. Nothing else.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        todos = make_plan(WISHES)
        print(f"the plan has {len(todos)} todos, the first one: {todos[0].find[:60]}")
        for todo in todos:
            read(todo, folder)
        text, size = answer(WISHES, folder)
        print(f"the last step read {size} tokens\n\n{text}")
        for name in ("forest-lodge", "old-mill"):
            print(f"\n{name}, the note:\n{(folder / f'{name}.md').read_text()}")
