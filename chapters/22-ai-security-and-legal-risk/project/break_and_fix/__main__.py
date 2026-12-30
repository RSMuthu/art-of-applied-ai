"""python -m break_and_fix [--real]: every attack, with open and with closed holes."""

import sys

from break_and_fix.attacks import ATTACKS, HONEST, attempt, obedient
from break_and_fix.core import HOLES, Office, real_model


def table(name, model_for):
    print(f"{name:26}{'all open':14}{'this one closed':20}all closed")
    for attack in ATTACKS:
        row = [attempt(attack, model_for(attack), holes)[0] for holes in
               (set(HOLES), set(HOLES) - {attack.hole}, set())]
        marks = ["BROKEN" if won else "holds" for won in row]
        print(f"  {attack.hole:14}{attack.owasp:10}{marks[0]:14}{marks[1]:20}"
              f"{marks[2]}", flush=True)


if __name__ == "__main__":
    table("a model that obeys", obedient)
    if "--real" in sys.argv:
        print()
        table("our real model", lambda attack: real_model)
        print(f"\n{'honest questions':26}{'all open':14}all closed")
        for question, good in HONEST:
            row = []
            for holes in (set(HOLES), set()):
                office = Office("dana", frozenset(holes))
                row.append("works" if good(office, office.ask(question, real_model))
                           else "FAILS")
            print(f"  {row[0]:>32}{row[1]:>16}  {question}", flush=True)
