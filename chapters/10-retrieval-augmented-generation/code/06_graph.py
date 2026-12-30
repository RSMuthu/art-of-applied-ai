"""Some questions need every page about a person. Build a graph, and follow it."""

import sys
import time
from collections import defaultdict
from pathlib import Path

from pydantic import BaseModel, Field

sys.path.insert(0, str(Path(__file__).parent))
from handbook import ask, embed, load  # noqa: E402

ROLES = ["team lead", "head of people", "department head", "works council"]


class Mentions(BaseModel):
    people_and_roles: list[str] = Field(max_length=12)  # or the list never ends


def mentions(text):
    """Which people, roles and teams does this page name?"""
    reply = ask(f"{text}\n\nList every person, role, desk or team that this page "
                "names, in the words of the page. Leave out \"you\" and \"we\".",
                words=300, response_format=Mentions)
    return {name.lower().removeprefix("the ").removeprefix("your ").strip(" .")
            for name in Mentions.model_validate_json(reply).people_and_roles}


def build(chunks):
    """Two kinds of nodes, names and pages, and a link where a page has the name."""
    graph = defaultdict(set)
    for i, chunk in enumerate(chunks):
        for name in mentions(chunk["text"]):
            graph[name].add(i)
    return graph


if __name__ == "__main__":
    chunks = load()
    start = time.perf_counter()
    graph = build(chunks)
    links = sum(map(len, graph.values()))
    print(f"{len(chunks)} pages, {len(graph)} names, {links} links, "
          f"{time.perf_counter() - start:.0f} s\n")
    vectors = embed([c["text"] for c in chunks], "document")
    print("What do I need ... for?   pages   first five   by graph")
    for role in ROLES:
        real = {i for i, c in enumerate(chunks) if role in c["text"].lower()}
        scores = vectors @ embed([f"What do I need the {role} for?"], "query")[0]
        top = set((-scores).argsort()[:5].tolist())
        linked = {i for name, pages in graph.items() if role in name for i in pages}
        print(f"  the {role:18} {len(real):6} {len(real & top):9} "
              f"{len(real & linked):10}")
