"""The design on one page: python -m support_design"""

from .core import (at_the_same_time, bill, budgets, four_weeks, places, read, values,
                   worst_guesses)

traffic, slo = read("traffic.toml"), read("slo.toml")
prices, now = read("prices.toml")["models"], values(traffic)

month = bill(now, prices)
mails = now["mails_a_day"] * 30
print(f"{mails:,} mails a month cost {month:,.0f} $, "
      f"or {100 * month / mails:.2f} cents each")
print(f"busiest hour: {at_the_same_time(now):.1f} calls at the same time, "
      f"so ask for {places(now)}\n")

print("nobody has measured these. What if they're 50% higher?")
for name, change in worst_guesses(traffic, prices):
    print(f"  {name:20}{change:+6.0%}")

print(f"\n{'promise':10} judged    good   target   budget left")
for name, row in budgets(list(four_weeks()), slo).items():
    note = "   nothing new goes live" if row["left"] <= 0 else ""
    print(f"{name:10} {row['judged']:6,} {row['good']:7.1%} {row['target']:8.1%} "
          f"{max(row['left'], 0):13.0%}{note}")
