"""Decision 3 on trial: does the model choose where it looks, or do we fetch it all?"""

import asyncio
import re
from typing import Literal

from pydantic import BaseModel
from world import calls, steps  # first, because it knows where the project is

from support_copilot import exam

LOOK = """You prepare tickets for the support team of Tallybook, an invoicing app.
You can look into four places:
- help: our help pages. Put what you search for into "words"
- account: plan, users and owner of this customer
- charges: what this customer has paid, and when
- problems: what's broken in our app at the moment
Reply with JSON only, for example {"look": "help", "words": "change the logo"}
Look into one place at a time. If you have what you need, reply {"look": "enough"}"""


class Look(BaseModel):
    look: Literal["help", "account", "charges", "problems", "enough"]
    words: str = ""


async def loop(ticket, client):
    """It stops when it has enough, turns in a circle, or has looked four times."""
    facts = {}
    for _ in range(4):
        seen = "\n\n".join(f"{name}:\n{text}" for name, text in facts.items())
        next_ = await asyncio.to_thread(
            steps.ask, LOOK, f"Ticket: {ticket}\n\nWhat we have so far:\n"
                             f"{seen or 'nothing'}", Look, 60)
        words = {"words": next_.words or ticket[:200]} if next_.look == "help" else {}
        name = " ".join([next_.look, *words.values()])
        if next_.look == "enough" or name in facts:
            break
        result = await client.call_tool(next_.look, words)
        facts[name] = "\n".join(c.text for c in result.content if c.type == "text")
    looked[ticket] = ", ".join(facts)
    return facts


async def main():
    print("where the model looked, when it went wrong")
    table = [f"\n{'':20} as wanted   page right   calls   tokens in   seconds"]
    for name, how in (("the model chooses", loop), ("we fetch it all", steps.look_up)):
        steps.look_up = how
        calls.clear()
        good = page = seconds = count = 0
        async for case, ticket, wrong, took in exam.run():
            good += not wrong
            page += not any(re.match("page ", w) for w in wrong)
            seconds, count = seconds + took, count + 1
            places = looked.pop(case["text"], None)
            if wrong and places is not None:
                print(f"  {case['text'][:40]:40} {places[:44]}", flush=True)
        table.append(f"{name:20} {good:3} of {count} {page:7} of {count} "
                     f"{len(calls) / count:7.1f} "
                     f"{sum(a for a, _ in calls) / count:11.0f} {seconds / count:9.1f}")
    print(*table, sep="\n")


if __name__ == "__main__":
    looked = {}
    asyncio.run(main())
