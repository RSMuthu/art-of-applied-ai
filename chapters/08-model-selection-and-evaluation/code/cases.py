"""Thirty cases from an invoicing assistant: ten easy, ten medium, ten hard.

Each one has a prompt, the right answer, and a check that code can do.
"""

import re

LABELS = "billing, bug, account or feature_request"
TICKETS = [  # easy: one label
    ("I was charged twice for March.", "billing"),
    ("The export button does nothing when I click it.", "bug"),
    ("How do I change the email address I log in with?", "account"),
    ("It would be great to have a dark mode.", "feature_request"),
    ("My card was declined, but the money is gone.", "billing"),
    ("The app crashes when I open an invoice with 50 lines.", "bug"),
    ("Please close my account and delete my data.", "account"),
    ("Could you add support for Swedish kronor?", "feature_request"),
    ("The PDF shows the total in the wrong font since the update.", "bug"),
    ("Why is there a 4 euro fee on my statement?", "billing"),
]
RECEIPTS = [  # medium: the amount paid, as a number
    ("LUIGI'S 2x pasta 24,00 1x water 3,50 TOTAL 27,50 EUR", 27.5),
    ("Dinner, Hotel Adler, 1.240,00 EUR, tip not included", 1240),
    ("Rail ticket £58.00 (incl. £2.00 booking fee)", 58),
    ("Annual plan $96.00, discount -$16.00, charged $80.00", 80),
    ("Subtotal $31.20, tax $2.50, total $33.70, paid by card", 33.7),
    ("Fare 142.00 + taxes 61.35 = 203.35 EUR", 203.35),
    ("3 seats x $15.00, one month free, amount due $30.00", 30),
    ("Deposit 200.00 paid in May, balance 350.00 paid today, total 550.00", 550),
    ("Parcel 18,49 €, insurance 3,00 € included", 18.49),
    ("Refund: -45.00. New charge: 60.00. Card charged 15.00", 15),
]
PROBLEMS = [  # hard: several steps
    ("An invoice of 200 euros has a 10% discount, then 20% VAT is added. "
     "What's the total in euros?", 216),
    ("An invoice from 20 January 2026 has to be paid within 14 days. It was paid on "
     "10 February 2026. How many days late was it?", 7),
    ("A client pays 1,200 euros in 5 equal parts. After 2 parts, how much is open?",
     720),
    ("The late fee is 1% per started week. An invoice of 800 euros is 16 days late. "
     "How high is the fee in euros?", 24),
    ("Three invoices are 120, 80 and 250 euros. The client paid 300, oldest first, in "
     "this order. How much of the last one is open?", 150),
    ("A total of 238 euros includes 19% VAT. What's the amount without VAT?", 200),
    ("A freelancer worked 7.5 hours a day for 6 days at 80 euros an hour. "
     "What's the invoice amount?", 3600),
    ("Of 48 invoices, a quarter are late. Half of the late ones were paid today. "
     "How many are still late?", 6),
    ("A subscription costs 30 euros a month, or 288 a year. How much does the yearly "
     "plan save over two years?", 144),
    ("An invoice has 12 items at 15 euros. Two were returned, and 25 euros of shipping "
     "are added. What's the total?", 175),
]
CASES = (
    [{"kind": "easy", "text": text, "answer": label, "prompt":
      f"Label this support ticket as {LABELS}. Reply with the label only.\n\n{text}"}
     for text, label in TICKETS]
    + [{"kind": "medium", "text": text, "answer": amount, "prompt":
        f"How much was paid in total? Reply with the number only.\n\n{text}"}
       for text, amount in RECEIPTS]
    + [{"kind": "hard", "text": text, "answer": number, "prompt":
        f"{text}\nThink step by step. The last line is the result, only the number."}
       for text, number in PROBLEMS])


def right(case, reply):
    """A label has to be the only one named. A number has to be the last one."""
    if isinstance(case["answer"], str):
        return re.findall(r"billing|bug|account|feature_request",
                          reply.lower()) == [case["answer"]]
    found = re.findall(r"\d[\d.,]*\d|\d", reply)
    if not found:
        return False
    last = found[-1]
    if re.search(r",\d\d$", last):  # 27,50 and 1.240,00 have a decimal comma
        last = last.replace(".", "").replace(",", ".")
    return abs(float(last.replace(",", "")) - case["answer"]) < 0.005
