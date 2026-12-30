"""Every agent waits for another one, and nobody is broken. It needs no model."""

import threading
from concurrent.futures import Future, ThreadPoolExecutor, TimeoutError
from graphlib import CycleError, TopologicalSorter

NEEDS = {"price": ["risks"], "risks": ["contracts"], "contracts": ["price"],
         "staff": []}


def run(needs, patience=1.0):
    """Each agent waits for what it needs, and then it works."""
    results = {name: Future() for name in needs}

    def agent(name):
        for other in needs[name]:
            results[other].result(timeout=patience)
        results[name].set_result(f"{name} is done")

    with ThreadPoolExecutor(len(needs)) as pool:
        jobs = {name: pool.submit(agent, name) for name in needs}
        for name, job in jobs.items():
            waiting = isinstance(job.exception(), TimeoutError)
            print(f"  {name:10} {'gave up waiting' if waiting else 'done'}")


def order(needs):
    """The supervisor looks at the plan before anybody starts."""
    try:
        return " -> ".join(TopologicalSorter(needs).static_order())
    except CycleError as error:
        return "a circle: " + " waits for ".join(reversed(error.args[1]))


if __name__ == "__main__":
    print("four agents, and each waits for at most a second")
    run(NEEDS)
    print(f"\nthe plan, checked first\n  {order(NEEDS)}")
    fixed = NEEDS | {"contracts": []}
    print(f"\nthe contracts don't need the price any more\n  {order(fixed)}")
    run(fixed)
