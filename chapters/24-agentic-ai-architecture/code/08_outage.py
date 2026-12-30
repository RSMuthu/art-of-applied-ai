"""The model is away for ten minutes, and 600 mails come in. Four plans."""

WAIT = 30  # seconds until we give up on a model that doesn't answer
SECOND = 6  # seconds for an answer from the second model


def no_plan(state, now):
    return WAIT, 1, False


def try_again(state, now):
    return 4 * WAIT, 4, False


def second_model(state, now):
    return WAIT + SECOND, 1, True


def second_model_and_fuse(state, now):
    """After five failures the first model isn't asked for a minute, then once."""
    if now < state.get("closed until", 0):
        return SECOND, 0, True
    state["failures"] = state.get("failures", 0) + 1
    if state["failures"] >= 5:
        state["closed until"] = now + 60
    return WAIT + SECOND, 1, True


if __name__ == "__main__":
    print(f"{'':24} answered   middle wait   calls to the dead model")
    for plan in (no_plan, try_again, second_model, second_model_and_fuse):
        state = {}
        rows = [plan(state, now) for now in range(600)]
        waits = sorted(w for w, _, _ in rows)
        print(f"{plan.__name__.replace('_', ' '):24} {sum(ok for *_, ok in rows):5} "
              f"{waits[300]:12} s {sum(calls for _, calls, _ in rows):17,}")
    print("\nand if the browser, our service and the gateway each try four times?")
    print(f"  one click, {4**3} calls")
