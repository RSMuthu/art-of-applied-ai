"""Ten answers from one agent, and three graders. Which score will you put online?"""

import re

ANSWERS = [  # what the agent wrote, and the number in the solution
    ("96.12", 96.124991), ("The accuracy is 0.873.", 0.873), ("1,204", 1204),
    ("12.5 %", 12.5), ("approximately 4.10", 4.1), ("0.0312", 0.03118),
    ("**42**", 42), ("The model reaches 71.4.", 74.1),
    ("I couldn't run the code.", 3.3), ("7", 7)]


def exact(answer, solution):
    return answer == str(solution)


def tolerant(answer, solution):
    """The last number in the text, and it may differ by a thousandth of its size."""
    numbers = re.findall(r"-?\d[\d,]*\.?\d*", answer)
    return bool(numbers) and abs(float(numbers[-1].replace(",", "")) - solution) <= (
        abs(solution) * 0.001)


def generous(answer, solution):
    """Any number that's close enough, and "close" is a bit too friendly."""
    numbers = re.findall(r"-?\d[\d,]*\.?\d*", answer)
    return any(abs(float(n.replace(",", "")) - solution) <= abs(solution) * 0.05
               for n in numbers)


if __name__ == "__main__":
    graders = (exact, tolerant, generous)
    print(f"{'':26} solution   " + "  ".join(g.__name__ for g in graders))
    for answer, solution in ANSWERS:
        marks = ("yes" if g(answer, solution) else "-" for g in graders)
        print(f"{answer:26} {solution:9}   " + "  ".join(
            mark.ljust(len(g.__name__)) for mark, g in zip(marks, graders)).rstrip())
    print(f"{'the score':38}" + "  ".join(
        f"{sum(g(a, s) for a, s in ANSWERS) * 10}%".ljust(len(g.__name__))
        for g in graders).rstrip())
