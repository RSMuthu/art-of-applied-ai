"""A long chat with an invoicing assistant, and what a good assistant remembers."""

FACTS = [  # said once, early on
    ("Hi, I'm Priya, I run a design studio in Leeds.",
     "Hello Priya! How can I help with your invoices?"),
    ("Please always answer me in one short sentence.", "Will do."),
    ("My biggest client is Northwind. Their contact is Tom Baker.",
     "Noted: Northwind, contact Tom Baker."),
    ("My payment terms are 30 days.", "Okay, 30 days."),
    ("I'm allergic to phone calls, so send reminders by email only.",
     "Reminders go out by email only."),
    ("My tax number is GB 482 9917 36.", "Saved, GB 482 9917 36."),
]
SMALL_TALK = [  # a normal working day, twelve invoices long
    (f"Invoice {n} to {client} for {amount} pounds, please.",
     f"Invoice {n} to {client} over {amount} pounds is ready.")
    for n, client, amount in zip(
        range(301, 313),
        ["Acme", "Birch", "Cobalt", "Dune", "Ember", "Fjord"] * 2,
        [420, 1150, 90, 780, 310, 2600, 505, 60, 1990, 240, 830, 75])
]
CHANGE = [("From now on my payment terms are 14 days, not 30.", "Changed to 14 days.")]
TURNS = FACTS + SMALL_TALK[:6] + CHANGE + SMALL_TALK[6:]

QUESTIONS = [  # and a word that has to be in the answer
    ("What's my name?", "Priya"),
    ("Which city is my studio in?", "Leeds"),
    ("Who's the contact at Northwind?", "Baker"),
    ("What are my payment terms now, in days?", "14"),
    ("How should reminders be sent, by phone or by email?", "email"),
    ("What's my tax number?", "482"),
    ("What was the amount of invoice 312?", "75"),
    ("What was the amount of invoice 303?", "90"),
]


def messages(turns):
    return [m for user, assistant in turns for m in (
        {"role": "user", "content": user}, {"role": "assistant", "content": assistant})]
