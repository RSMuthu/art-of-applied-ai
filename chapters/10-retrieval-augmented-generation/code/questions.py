"""Questions for the handbook: the kind, the right chunk, and a fact in the answer.

A code can be explained in two places. The table of all forms counts too.
"""

QUESTIONS = [
    # words: people say it in their own words
    ("words", "Can I sleep in on Mondays and work until nine in the evening?",
     "overtime#Normal hours", "21:00"),
    ("words", "My daughter has a fever. Do I have to take vacation?",
     "sick-leave#A sick child", "10 days"),
    ("words", "I threw away the bill from the restaurant. What now?",
     "expenses#When a receipt is missing", "FI-105"),
    ("words", "A supplier sent me a bottle of wine for 60 euros. May I drink it?",
     "meals-with-clients#Accepting gifts", "40 euros"),
    ("words", "Somebody stole my computer on the train.",
     "equipment#Lost or stolen", "4400"),
    ("words", "I clicked on a link in a strange mail. Who do I call?",
     "security-incidents#How to report", "4499"),
    ("words", "My old classmate would be a great mechanic. What do I get for it?",
     "referrals#The bonus", "2,500"),
    ("words", "Can I spend a month working from my parents' place in Italy?",
     "remote-work-2026#Working from abroad", "30 days"),
    ("words", "I want to teach yoga on weekends for money.",
     "side-jobs#What's allowed", "HR-260"),
    ("words", "I got sick on the beach. Are my free days lost?",
     "vacation-2026#Falling ill on vacation", "doctor's note"),
    ("words", "My computer is painfully slow.",
     "equipment#Replacing a laptop", "IT-07"),
    ("words", "I'd like to be at home longer with the baby, without salary.",
     "parental-leave#Unpaid time", "third birthday"),
    # codes: a number or a name that has to match exactly
    ("codes", "What does E-809 mean?", "it-access#The VPN", "blocks"),
    ("codes", "What do I do about E-619?", "it-access#The VPN", "portal"),
    ("codes", "EX-22", "expenses#Codes", "ooks and courses"),
    ("codes", "What is HR-245 for?", "forms#Which form is for what", "address"),
    ("codes", "Who gets form CO-303?", "meals-with-clients#Accepting gifts",
     "ompliance"),
    ("codes", "Who is Ewa Mazur?", "country-poland#Salary", "Poland"),
    ("codes", "Who is Kari Lund?", "country-norway#Salary", "Norway"),
    ("codes", "SA-401", "safety#Accidents", "ccident"),
    # place: many pages look the same, and one country or city is the right one
    ("place", "How long is the notice period in Norway?",
     "country-norway#Leaving Kestrel", "12 weeks"),
    ("place", "How long is the notice period in Spain?",
     "country-spain#Leaving Kestrel", "2 weeks"),
    ("place", "Is there a 13th salary in Portugal?",
     "country-portugal#Salary", "June and November"),
    ("place", "From which day on do I need a doctor's note in Poland?",
     "country-poland#Illness", "day 1"),
    ("place", "When do the doors open in Gdansk?",
     "office-gdansk#Opening hours", "5:30"),
    ("place", "Can I park in Oslo?", "office-oslo#Parking and visitors", "6 parking"),
    ("place", "Who decides in Lyon when the site manager is away?",
     "office-lyon#What it's for", "Rita Fonseca"),
    ("place", "How much can a hotel cost in Dublin, Ireland?",
     "travel-allowances#Meals and hotels in our countries", "160"),
    ("place", "How many more vacation days do people in France get?",
     "country-france#Vacation and holidays", "5 more"),
    ("place", "Is 17 May free in Norway?",
     "country-norway#Vacation and holidays", "17 May"),
    # parts: one of 300 entries in the catalogue, and only the number is different
    ("parts", "How much is KB-4593?", "KB-4593", "56.50"),
    ("parts", "On which shelf is KB-4267?", "KB-4267", "E8"),
    ("parts", "KB-4061", "KB-4061", "rake pad"),
    ("parts", "What is part KB-4186?", "KB-4186", "ront light"),
    ("parts", "I need a new KB-4152. Where is it?", "KB-4152", "F18"),
    ("parts", "How much is KB-4504?", "KB-4504", "5.50"),
    ("parts", "On which shelf is KB-4988?", "KB-4988", "E16"),
    ("parts", "KB-4074", "KB-4074", "nner tube"),
    ("parts", "What is part KB-4763?", "KB-4763", "nner tube"),
    ("parts", "I need a new KB-4062. Where is it?", "KB-4062", "D36"),
]
FORMS = "forms#Which form is for what"


def place(ranked, question):
    """The place of the right chunk in a list of ids, starting with 1."""
    kind, _, right, _ = question
    good = {right, FORMS} if kind == "codes" and "#A" in right else {right}
    return next((n for n, i in enumerate(ranked, 1) if i in good), 999)


NO_ANSWER = [  # the handbook says nothing about these
    "Can I bring my dog to the office?",
    "How much does the company pay into my pension?",
    "Is there a gym in the Munich office?",
    "What's the notice period in Italy?",
    "Can I get paid in dollars?",
    "How many shares do I get after two years?",
]
