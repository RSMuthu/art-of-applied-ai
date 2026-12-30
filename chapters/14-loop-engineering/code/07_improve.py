"""The outer loop: the failures write the next prompt, and the exam decides about it."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from tickets import EXAM, PRACTICE, TEAMS  # noqa: E402
from workshop import ask  # noqa: E402


def sort(mail, rules):
    text = ask(f"Which team gets this mail? {', '.join(TEAMS)}.\n{rules}\n\n"
               f"Mail: {mail}\n\nReply with the name of the team only.", words=8)
    return next((t for t in TEAMS if t in text.lower()), "nobody")


def score(cases, rules):
    """The number of right ones, and a line for each wrong one."""
    wrong = [f"- {mail!r} went to {got}, and {team} is right"
             for mail, team in cases if (got := sort(mail, rules)) != team]
    return len(cases) - len(wrong), wrong


def suggest(rules, wrong, worse):
    return ask("A program sorts mails for a bike company. These are its rules:\n"
               f"{rules or '(none yet)'}\n\nIt got these wrong:\n" + "\n".join(wrong)
               + (f"\n\nThis version didn't help:\n{worse}" if worse else "")
               + "\n\nWrite better rules: at most 8 short lines, one for each kind of "
               "mail. Keep what works. Don't quote the mails. Reply with the rules "
               "only.", words=300)


if __name__ == "__main__":
    rules = worse = ""
    good, wrong = score(PRACTICE, rules)
    exam, _ = score(EXAM, rules)
    print(f"round 0: practice {good} of {len(PRACTICE)}, exam {exam} of {len(EXAM)}",
          flush=True)
    for n in range(1, 5):
        new = suggest(rules, wrong, worse)
        better, still_wrong = score(PRACTICE, new)
        now, _ = score(EXAM, new)
        keep = better > good and now >= exam
        print(f"round {n}: practice {better} of {len(PRACTICE)}, exam {now} of "
              f"{len(EXAM)} -> {'keep' if keep else 'throw away'}", flush=True)
        if keep:
            rules, good, exam, wrong, worse = new, better, now, still_wrong, ""
        else:
            worse = new  # without this, the model would write the same rules again
    print(f"\nthe rules in the end:\n{rules}")
