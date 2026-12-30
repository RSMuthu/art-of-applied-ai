"""It repairs A and breaks B, then repairs B and breaks A. Who notices?"""

from itertools import cycle

VERSIONS = {  # two rules for the same discount, and the model keeps one of them
    "from 10 pieces on": lambda pieces, member: 0.10 if pieces >= 10 else 0.0,
    "for members": lambda pieces, member: 0.05 if member else 0.0,
}
CHECKS = [((10, False), 0.10), ((1, True), 0.05), ((1, False), 0.0)]


def failing(rule):
    return [args for args, right in CHECKS if rule(*args) != right]


def compare_with_last(history):
    """"The same checks fail as last time." It sounds right."""
    return len(history) > 1 and history[-1] == history[-2]


def compare_with_best(history, patience=3):
    """The best round so far is some rounds ago."""
    counts = [len(failures) for failures in history]
    return len(counts) - 1 - counts.index(min(counts)) >= patience


if __name__ == "__main__":
    for name, rule in VERSIONS.items():
        print(f"the discount {name}: fails for {failing(rule)}")
    for stuck in (compare_with_last, compare_with_best):
        history = []
        for rule in cycle(VERSIONS.values()):
            history.append(failing(rule))
            if stuck(history) or len(history) == 500:
                break
        print(f"{stuck.__name__.replace('_', ' ')}: stops after {len(history)} rounds")
