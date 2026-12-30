"""uv run python -m ai_gateway.keys shop-cork 5: a new key, with 5 dollars a month."""

import sys

from ai_gateway.app import ledger

if __name__ == "__main__":
    name, budget = sys.argv[1], float(sys.argv[2])
    print(f"{name} may spend {budget:.2f} dollars a month. We can't show this again:")
    print(ledger.new_key(name, budget))
