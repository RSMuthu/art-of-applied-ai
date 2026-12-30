"""Two agents write one half of a program each. Do the halves fit together?"""

import re
import sys
from pathlib import Path

from pydantic_monty import Monty, MontyError

sys.path.insert(0, str(Path(__file__).parent))
from crew import ask, meter, tokens  # noqa: E402

TASKS = [  # the first half, the second half, and a test for both together
    ("parse(line) reads an order line such as '2 x bell at 12.50'",
     "total(orders) gets a list of what parse returns, and adds up what they cost",
     "total([parse('2 x bell at 12.50'), parse('1 x lock at 40.00')]) == 65"),
    ("read_route(text) reads a route such as 'Tartu 0, Elva 27, Valga 89', with the "
     "kilometres from the start",
     "longest_leg(route) gets what read_route returns, and gives the longest distance "
     "between two neighbours",
     "longest_leg(read_route('Tartu 0, Elva 27, Valga 89')) == 62"),
    ("pack(words) puts a list of words into one string",
     "unpack(text) gets what pack returns, and gives the list of words back",
     "unpack(pack(['red bell', 'lock', 'lamp'])) == ['red bell', 'lock', 'lamp']"),
    ("read_hours(text) reads opening hours such as 'Mon 9-18, Sat 10-14'",
     "is_open(hours, day, hour) gets what read_hours returns, a day such as 'Mon', and "
     "a full hour, and gives True or False",
     "is_open(read_hours('Mon 9-18, Sat 10-14'), 'Sat', 11) is True"),
    ("read_stock(text) reads a stock list such as 'bell 4; lock 1; lamp 0'",
     "missing(stock, order) gets what read_stock returns and an order such as "
     "{'bell': 2, 'lamp': 1}, and gives a list of the things that aren't there",
     "missing(read_stock('bell 4; lock 1; lamp 0'), {'bell': 2, 'lamp': 1}) "
     "== ['lamp']"),
    ("read_date(text) reads a date such as '7 March 2026'",
     "earlier(a, b) gets two results of read_date, and gives the earlier one",
     "earlier(read_date('7 March 2026'), read_date('30 January 2026')) == "
     "read_date('30 January 2026')"),
]


def write(what, more=""):
    text = ask("coder", f"Write this in Python, without imports: {what}. {more}\n"
                        "Reply with one block of code, without examples.")
    blocks = re.findall(r"```(?:python)?\n(.*?)```", text, re.S)
    return blocks[0] if blocks else text


def works(program, test):
    try:
        with Monty() as pool, pool.checkout(
                limits={"max_feed_duration_secs": 1.0}) as session:
            return session.feed_run(f"{program}\n{test}") is True
    except MontyError:
        return False


ALONE = "A colleague writes the other function, so write only this one."


def two(first, second):
    return write(first, ALONE) + "\n" + write(second, ALONE)


def two_with_a_plan(first, second):
    plan = ask("lead", f"One colleague writes {first}. Another one writes {second}. "
                       "What exactly does the first function return? Answer in one "
                       "sentence, with its value for the example.")
    return write(first, f"{ALONE} {plan}") + "\n" + write(second, f"{ALONE} {plan}")


def one(first, second):
    return write(f"{first}, and {second}")


if __name__ == "__main__":
    print(f"{'':42} works    tokens")
    for name, way in (("two agents", two), ("two agents, and a lead who decides first",
                                            two_with_a_plan), ("one agent", one)):
        meter.clear()
        good = [works(way(a, b), test) for a, b, test in TASKS]
        print(f"{name:42} {sum(good)} of {len(TASKS)} {tokens():8,}   "
              f"{' '.join('+' if g else '-' for g in good)}", flush=True)
