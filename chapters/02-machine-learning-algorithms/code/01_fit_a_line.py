"""Learning is turning two numbers until the error stops shrinking."""

import numpy as np

from invoices import make, split

X, days, _ = make(2000)
share = X[:, 2]  # the customer's share of past invoices that were late
x, x_new, y, y_new = split(share, days)

slope, start = 0.0, 0.0
for step in range(1, 2001):
    error = start + slope * x - y  # positive: we guessed too many days
    slope -= 0.5 * 2 * (error * x).mean()  # move each number against the error
    start -= 0.5 * 2 * error.mean()
    if step in (1, 10, 100, 2000):
        print(f"step {step:5}  days = {start:6.2f} + {slope:5.2f} x share   "
              f"typical miss {np.sqrt((error**2).mean()):.2f} days")

exact_slope, exact_start = np.polyfit(x, y, 1)
print(f"exact answer days = {exact_start:6.2f} + {exact_slope:5.2f} x share\n")

miss = np.sqrt(((start + slope * x_new - y_new) ** 2).mean())
always_mean = np.sqrt(((y.mean() - y_new) ** 2).mean())
print(f"typical miss on 500 new invoices: {miss:.2f} days")
print(f"always guessing the average:      {always_mean:.2f} days")
