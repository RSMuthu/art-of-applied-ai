"""Every step is right 95% of the time. How often is the whole chain right?"""

STEP = 0.95     # a step gives the right result
CAUGHT = 0.80   # a check notices a wrong one


def chain(steps, tries=1):
    """After a caught mistake the step runs again, `tries` times at most."""
    step = STEP * sum(((1 - STEP) * CAUGHT) ** n for n in range(tries))
    return step ** steps


if __name__ == "__main__":
    print("steps   no checks   a check and one more try   and two more")
    for steps in (1, 3, 5, 10, 20):
        print(f"{steps:5} {chain(steps):11.0%} {chain(steps, 2):26.0%} "
              f"{chain(steps, 3):14.0%}")
