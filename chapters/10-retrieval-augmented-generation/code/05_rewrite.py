"""People don't type search queries. Three ways to turn a message into one."""

import sys
from pathlib import Path

from pydantic import BaseModel, Field

sys.path.insert(0, str(Path(__file__).parent))
from handbook import ask, embed, load  # noqa: E402

CHATS = [  # what was said before, the last message, and the chunk that answers it
    (["How long is the notice period in Norway?", "12 weeks."],
     "And in Spain?", "country-spain#Leaving Kestrel"),
    (["Can I park in Oslo?", "Yes, there are 6 parking spaces."],
     "What about Gdansk, I'm there on Monday", "office-gdansk#Parking and visitors"),
    (["What does E-619 mean?", "Your certificate has expired."],
     "ok and how do I get rid of it", "it-access#The VPN"),
    (["Do I get a phone?", "Only people on call and in sales get one."],
     "I'm on call next week actually. do I get money for that too?",
     "overtime#On call"),
    (["My son is born in May.", "Congratulations! You have 12 weeks at full pay."],
     "and can I split them?", "parental-leave#Birth and adoption"),
    ([], "hi! so I was in Madrid for the fair, everything was full, and in the end I "
     "took a room for 190 a night. my boss says that's a problem?? is it",
     "travel-booking#Hotels"),
    ([], "long story. I crashed with the leasing bike on Saturday, I'm fine, the "
     "bike isn't, do I have to pay the 400 euros now",
     "company-bikes#Repairs"),
    ([], "not sure if you're the right one to ask but somebody in my team keeps making "
     "jokes about where I come from and I don't want to make it a big thing",
     "conduct#If something happens"),
    ([], "I won't be here in August, we're going to Canada for a month, just so you "
     "know. or do I need to do something", "vacation-2026#Asking for vacation"),
    ([], "bought a chair for my room at home, 280, from my own money",
     "remote-work-2026#Your desk at home"),
]
REWRITE = """{chat}

Write the last message of the employee as one short question that somebody understands \
without the rest. Keep names and codes. Reply with the question only."""
NAMED = """{chat}

What does the employee want to know from the handbook? Write it as one full question, \
with every name, place and code that somebody needs who only sees your question. Reply \
with the question only."""
SEVERAL = """{chat}

What would you search for in an employee handbook to answer the last message? Write \
three short and different search queries."""
MADE_UP = """{chat}

Write the two sentences of an employee handbook that would answer the last message. \
Make up the details."""


class Searches(BaseModel):
    queries: list[str] = Field(min_length=3, max_length=3)


def fuse(orders, k=60):
    points = {}
    for order in orders:
        for n, i in enumerate(order[:10], 1):
            points[i] = points.get(i, 0) + 1 / (k + n)
    return sorted(points, key=points.get, reverse=True)


def queries(way, chat, message):
    if way == "as it is":
        return [message], "query"
    if way == "one question":
        return [ask(REWRITE.format(chat=chat), words=60)], "query"
    if way == "... with names":
        return [ask(NAMED.format(chat=chat), words=60)], "query"
    if way == "three searches":
        text = ask(SEVERAL.format(chat=chat), words=200, response_format=Searches)
        return Searches.model_validate_json(text).queries, "query"
    return [ask(MADE_UP.format(chat=chat), words=120)], "document"


if __name__ == "__main__":
    chunks = load()
    ids = [c["id"] for c in chunks]
    vectors = embed([c["text"] for c in chunks], "document")
    print("the message ...    first place   first five")
    for way in ("as it is", "one question", "... with names", "three searches",
                "a made-up page"):
        places = []
        for before, message, right in CHATS:
            lines = [f"{'Employee' if i % 2 == 0 else 'Assistant'}: {t}"
                     for i, t in enumerate([*before, message])]
            texts, kind = queries(way, "\n".join(lines), message)
            scores = embed(texts, kind) @ vectors.T
            order = [ids[i] for i in fuse([(-row).argsort() for row in scores])]
            places.append(order.index(right) + 1 if right in order else 99)
            if way in ("one question", "... with names") and len(places) in (1, 6):
                print(f"    {message[:40]} -> {texts[0][:120]}")
        print(f"{way:16} {sum(p == 1 for p in places):6} of 10 "
              f"{sum(p <= 5 for p in places):6} of 10", flush=True)
