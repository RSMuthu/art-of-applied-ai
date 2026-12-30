"""What will a team cost? Work it out before you build it."""

PRICE_IN, PRICE_OUT = 3, 15  # euros for a million tokens. Put in your own prices


def agent(rounds, start=1500, step=900, answer=250):
    """Each round sends everything again, so the bill grows with the square."""
    tokens_in = sum(start + n * step for n in range(rounds))
    return tokens_in, rounds * answer


def team(workers, rounds, checks=0):
    """A lead plans and writes, the workers read, and a critic goes through it."""
    parts = [agent(2)] + [agent(rounds)] * workers + [agent(2)] * checks
    return sum(i for i, _ in parts), sum(o for _, o in parts)


DESIGNS = {
    "one call": agent(1, start=4000), "one agent, 5 rounds": agent(5),
    "one agent, 15 rounds": agent(15), "3 workers, 5 rounds": team(3, 5),
    "3 workers, 5 rounds, 2 checks": team(3, 5, 2),
    "10 workers, 10 rounds, 2 checks": team(10, 10, 2)}

if __name__ == "__main__":
    base = sum(DESIGNS["one call"])
    print(f"{'':32} tokens    times   1,000 questions")
    for name, (tokens_in, tokens_out) in DESIGNS.items():
        total = tokens_in + tokens_out
        euros = (tokens_in * PRICE_IN + tokens_out * PRICE_OUT) / 1000
        print(f"{name:32}{total:7,} {total / base:8.0f} {euros:10,.0f} euros")
