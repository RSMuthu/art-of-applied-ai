"""A customer got a bad answer. The trace says which step to repair."""

import desk
import traced


def again(span, page=None):
    """Run the last step once more, with what it saw, or with another page."""
    messages = span["messages"]
    if page:
        ticket = messages[1]["content"].split("Ticket: ", 1)[1]
        messages = desk.question(ticket, page)
    return desk.write(messages).choices[0].message.content


if __name__ == "__main__":
    traced.handle(desk.TICKETS[0]["text"], customer="harbour-bakery")
    steps = {s["name"]: s for s in traced.SPANS}
    print("the ticket:", steps["ticket"]["ticket"])
    print("the answer:", steps["ticket"]["result"])
    print("\nstep by step")
    print("  label: ", steps["label"]["result"])
    print("  search:", steps["search"]["result"], steps["search"]["score"])
    same = again(steps["write"]) == steps["write"]["result"]
    print("\nthe same input once more, the same answer?", same)
    print("\nwith the right page:", again(steps["write"], "Refunds"))
