"""A large model writes the exercises for the small one."""

import json
import random

from small import DATA, MODEL, core

ABOUT = {
    "billing": ("what Tallybook charges for its own plans", [
        "a charge on the card", "the price of a plan", "a refund", "a receipt",
        "more users on the bill than in the team", "a voucher code", "yearly payment",
        "the wrong company name on Tallybook's own bill"]),
    "bug": ("something in the app that behaves incorrectly", [
        "the client list", "the PDF of an invoice", "sending e-mails", "a total",
        "the phone app", "the search", "a report", "the payment page for clients",
        "a button", "invoices that repeat every month"]),
    "account": ("login, access, users, ownership, security or deleting data", [
        "a lost phone", "a colleague who left", "the owner of the workspace",
        "a strange login", "the e-mail address for signing in", "an invitation",
        "closing the account", "the rights of a bookkeeper"]),
    "how_to": ("how to do something that the app can already do", [
        "a logo", "payment terms", "a credit note", "importing clients", "reminders",
        "an export for the tax office", "numbers of invoices", "a discount"]),
    "feature_request": ("something that the app can't do yet", [
        "another language", "a link to other software", "a new field", "a dark screen",
        "signatures", "stock", "time tracking", "a way to pay in parts"]),
}
URGENT = {
    "high": "they can't work, or are losing money right now, or it's a security risk",
    "normal": "it's a real problem or has a deadline, but there's a way around it",
    "low": "a question, an idea or a small flaw, and there's no hurry",
}
WRITERS = ["a stressed cafe owner", "a polite accountant", "a carpenter who writes "
           "very short", "somebody whose first language isn't English", "a lawyer",
           "somebody who's angry and uses capitals", "a photographer", "a founder"]
SOUND = [e["text"] for e in core.load_prompt("v1")["examples"]]  # not in the exam
NEVER = {("how_to", "high"), ("feature_request", "high")}  # nobody has sent us one


def write(category, urgency, dice):
    about, topics = ABOUT[category]
    one, two = dice.sample(SOUND, 2)
    reply = core.litellm.completion(
        model=MODEL, temperature=1, max_tokens=80, timeout=120,
        seed=dice.randrange(10**6), messages=[{"role": "user", "content":
            "Write one support ticket to Tallybook, an invoicing app for small "
            f"businesses.\nIt's about {about}. Here: {dice.choice(topics)}.\n"
            f"How urgent: {URGENT[urgency]}.\nWho writes: {dice.choice(WRITERS)}.\n\n"
            f"Our customers sound like this:\n- {one}\n- {two}\n\n"
            "Write 8 to 35 words, in plain everyday words. No greeting, no name, no "
            "e-mail address. Don't say how urgent it is. Reply with the ticket only."}])
    return " ".join(reply.choices[0].message.content.split()).strip('"')


if __name__ == "__main__":
    dice, pairs = random.Random(11), [
        (c, u) for c in ABOUT for u in URGENT if (c, u) not in NEVER]
    with (DATA / "raw.jsonl").open("w") as file:
        for n in range(30 * len(pairs)):
            category, urgency = pairs[n % len(pairs)]
            row = {"text": write(category, urgency, dice), "category": category,
                   "urgency": urgency, "source": MODEL}
            file.write(json.dumps(row, ensure_ascii=False) + "\n")
            if n < len(pairs):
                print(f"{category} {urgency}: {row['text']}\n", flush=True)
    print(f"{n + 1} tickets")
