"""An answer has three sentences, and one of them is made up. Who notices?"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from kestrel import yes  # noqa: E402

PAGES = {
    "sick": "Call or write to your team lead before 9:30 on the first day. You don't "
            "have to say what you have. We need a note from the fourth day on. You can "
            "stay at home for up to 10 days a year for each child under 12.",
    "bike": "After 6 months at Kestrel you can lease a bike. It costs 1% of its price "
            "each month, taken from your salary. One service a year is free. You pay "
            "for damage from accidents up to 100 euros, the insurance pays the rest. "
            "After 36 months you can buy the bike for 15% of its price.",
    "vacation": "You get 28 vacation days a year if you work five days a week. Enter "
                "your dates in the People portal at least two weeks before. You can "
                "take up to 5 days into the next year. Use them by 31 March."}
ANSWERS = [  # the page, the sentences, and the one that isn't on the page (or None)
    ("sick", ["Write to your team lead before 9:30.", "You need a note from day four.",
              "You don't have to say what you have."], None),
    ("sick", ["Call your team lead before 9:30.", "Tell them what illness you have.",
              "You need a note from the fourth day on."], 1),
    ("sick", ["You can stay at home for a child under 12.",
              "You get 10 days a year for each child.",
              "Grandparents get these days as well."], 2),
    ("bike", ["You can lease a bike after 6 months.",
              "It costs 1% of its price each month.", "One service a year is free."],
     None),
    ("bike", ["Damage from an accident costs you 100 euros at most.",
              "The insurance pays the rest.", "We replace a stolen bike for free."],
     2),
    ("bike", ["After 36 months you can buy your bike.", "It costs 10% of its price.",
              "Until then you pay 1% a month."], 1),
    ("vacation", ["You have 28 vacation days if you work five days a week.",
                  "Enter your dates two weeks before.",
                  "You can take 5 days into the next year."], None),
    ("vacation", ["You can take 5 days into the next year.",
                  "Use them by the end of June.", "You have 28 days a year."], 1)]


QUESTIONS = ("Does the page say that?", "Is that true, according to the page?")


def numbers_fit(sentence, page):
    """Every number in the sentence is on the page. Costs nothing."""
    return set(re.findall(r"\d+", sentence)) <= set(re.findall(r"\d+", page))


def proven(sentence, page, question=QUESTIONS[1]):
    return numbers_fit(sentence, page) and yes(
        f'A page of our handbook:\n{page}\n\nAn answer says: "{sentence}"\n\n'
        f"{question}")


def check(question, split=True):
    """How many invented sentences are found, and how many good ones are blamed?"""
    found = blamed = 0
    for name, sentences, bad in ANSWERS:
        if split:
            doubts = [i for i, s in enumerate(sentences)
                      if not proven(s, PAGES[name], question)]
            found, blamed = found + (bad in doubts), blamed + sum(
                i != bad for i in doubts)
        elif not proven(" ".join(sentences), PAGES[name], question):
            found, blamed = found + (bad is not None), blamed + (bad is None)
    return found, blamed


if __name__ == "__main__":
    print(f"{'':54} found   wrongly blamed")
    for question in QUESTIONS:
        for split, name, of in ((False, "the whole answer", "3 answers"),
                                (True, "each sentence", "19 sentences")):
            found, blamed = check(question, split)
            print(f"{question:37} {name:16} {found} of 5   {blamed} of {of}",
                  flush=True)
