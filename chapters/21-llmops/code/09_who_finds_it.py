"""Which live answers are wrong? A second reader should point at them."""

import os

import desk

OTHER = os.getenv("COURSE_READER", "ollama_chat/mistral")
RULES = ("Tallybook support sorts tickets.\n"
         "Categories: billing (charges, refunds, plans, prices, receipts), bug (the "
         "product behaves incorrectly), account (login, access, users, deleting data), "
         "how_to (asks how to do something that exists), feature_request (asks for "
         "something that doesn't exist).\n"
         "Urgency: high (can't work, is losing money, or a security risk), normal "
         "(there's a problem or a deadline, but it can wait a day), low (questions, "
         "ideas, small flaws).\n\n")


def quick(ticket, reader):
    """The reader doesn't hear the first answer, so that it can't just nod."""
    reply = desk.litellm.completion(
        model=reader, temperature=0, max_tokens=60, timeout=60, messages=[{
            "role": "user", "content": f"{RULES}Ticket: {ticket}\n\nReply with JSON "
            'only: {"category": "...", "urgency": "..."}'}])
    try:
        found = desk.triage.Labels.model_validate_json(
            desk.triage.last_json(reply.choices[0].message.content))
    except ValueError:
        return None
    return found.category, found.urgency


def careful(ticket):
    """Chapter 5's second prompt, with examples and measured on the same exam."""
    found = desk.triage.classify(ticket, "v2")
    return found.category, found.urgency


READERS = {"a quick prompt, the same model": lambda t: quick(t, desk.MODEL),
           "a quick prompt, another model": lambda t: quick(t, OTHER),
           "our own second prompt": careful}

if __name__ == "__main__":
    first, wrong = {}, set()
    for t in desk.TICKETS:
        got = desk.label(t["text"])
        first[t["id"]] = got.category, got.urgency
        if first[t["id"]] != (t["category"], t["urgency"]):
            wrong.add(t["id"])
    n, unseen = len(first), set(wrong)
    print(f"{n} tickets, {len(wrong)} of them with a wrong label\n")
    print(f"{'read the tickets where ...':40} tickets   wrong   one in")
    print(f"{'(any ten, on average)':40} {10:7} {10 * len(wrong) / n:7.1f} "
          f"{n / len(wrong):8.1f}")
    for name, read in READERS.items():
        doubt = {t["id"] for t in desk.TICKETS if read(t["text"]) != first[t["id"]]}
        found = doubt & wrong
        unseen -= found
        print(f"{name + ' disagrees':40} {len(doubt):7} {len(found):7} "
              f"{len(doubt) / max(len(found), 1):8.1f}", flush=True)
    print(f"\nwrong, and nobody disagreed: {len(unseen)}")
    for t in desk.TICKETS:
        if t["id"] in unseen:
            print(f"  {first[t['id']][0]}, and not {t['category']}: {t['text'][:58]}")
