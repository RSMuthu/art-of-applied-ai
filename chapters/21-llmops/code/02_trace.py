"""One ticket, and everything that happened to it."""

import desk
import traced

if __name__ == "__main__":
    for ticket in desk.TICKETS[:3]:
        traced.SPANS.clear()
        traced.handle(ticket["text"], customer="harbour-bakery")
        print(f"{ticket['id']}: {ticket['text'][:70]}")
        traced.tree(traced.SPANS)
        print()
