# support-platform-design

The design of Tolk, a made-up company that answers customer mails for forty online shops. There's nothing to deploy here. It's the pile of documents that you'd want to have before somebody writes the first line of the product, and a small program that checks if they still agree with each other.

```bash
cd chapters/24-agentic-ai-architecture/project
uv run python -m support_design
```

You get one page: what a month costs, how many calls run at the same time in the busiest hour, which guess would hurt most, and how much of each promise is used up.

## Files

| File | What's in it |
|---|---|
| `docs/design.md` | The whole system on three pages, with a list of what isn't built |
| `docs/decisions/` | Five decision records. Number 2 was a mistake, and number 4 replaced it |
| `traffic.toml` | Each assumption with its source: measured, contract, or guess |
| `prices.toml` | What the models cost, from where, and since when |
| `slo.toml` | The three promises: available, fast, right |
| `support_design/core.py` | The bill, the seats, the worst guesses, the budgets |

## Use it for your own system

1. Write your numbers into `traffic.toml`. Be honest about the word "guess".
2. Run the program, and measure the guess at the top of the list first.
3. Put your walls into the tests, such as the 10,000 dollars a month in `test_the_design_stays_inside_its_walls`. When the traffic grows or a price changes, the build tells you before finance does.
4. Replace `four_weeks()` in `core.py` with a query on your own log. The one here makes up four weeks of traffic, always the same ones.

## What it can't do

- It works with averages. The line in front of the server in the busiest hour is in `code/04_waiting.py`.
- It knows two models and one price for each. Discounts for batches aren't in there.
- It can't tell you if a decision is good. It only notices when the documents contradict each other.

Tests run without a model: `uv run pytest chapters/24-agentic-ai-architecture`.
