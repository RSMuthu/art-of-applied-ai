"""A list of risks that complains when nobody looks after it."""

import json
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
TODAY = date(2026, 12, 23)  # your version uses date.today()


def problems(risk, today=TODAY, root=HERE.parent):
    """Why this line of the list is only decoration."""
    found = []
    if not risk["owner"]:
        found.append("nobody owns it")
    if not (root / risk["check"]).is_file():
        found.append(f"its check {risk['check']} doesn't exist")
    if date.fromisoformat(risk["review"]) < today:
        found.append(f"should have been looked at by {risk['review']}")
    return found


if __name__ == "__main__":
    risks = json.loads((HERE / "11_risks.json").read_text())
    risks.sort(key=lambda r: -r["how bad"] * r["how often"])
    for risk in risks:
        print(f"{risk['how bad'] * risk['how often']}  {risk['risk']}")
        for problem in problems(risk):
            print(f"     ! {problem}")
    bad = sum(bool(problems(risk)) for risk in risks)
    print(f"\n{bad} of {len(risks)} risks aren't looked after, so the build stops")
