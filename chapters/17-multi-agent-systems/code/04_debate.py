"""Three agents argue, or three agents vote. Which one gets more right?"""

import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from crew import DOCS, ask, meter, tokens  # noqa: E402

CASES = [  # the documents, a question with one number as its answer, and the number
    (["letter-lawyer.md"], "If the court gives the customer all she asks for, how much "
     "does the company itself have to pay, in euros?", 110000),
    (["accounts-2025.md"], "By how many euros did the material get more expensive than "
     "in 2024?", 277000),
    (["customers-2025.md"], "How many euros of sales came from customers other than "
     "Velocargo?", 1675100),
    (["contract-velocargo.md"], "How many trailers more than the minimum did Velocargo "
     "order in 2025?", 740),
    (["loan-agreement.md"], "How many euros of the loan are open at the end of 2027?",
     480000),
    (["lease-workshop.md"], "How many square metres of the building aren't offices?",
     1610),
    (["staff-list.md"], "How many welders are left if all who can retire this year do?",
     3),
    (["inventory.md"], "How many finished trailers are there, of both models?", 259),
]


def number(text):
    found = re.findall(r"\d[\d,]*", text.split("ANSWER")[-1])
    return int(found[-1].replace(",", "")) if found else None


def first(names, question):
    text = "\n\n".join(DOCS[name] for name in names)
    prompt = (f"{text}\n\n{question}\nThink in two or three sentences. Then write "
              "ANSWER and the number.")
    return prompt, [ask("vote", prompt, temperature=0.8) for _ in range(3)]


def argue(prompt, answers):
    """Everybody reads the two others, and may change their mind."""
    for i in range(3):
        others = "\n---\n".join(a for j, a in enumerate(answers) if j != i)
        yield ask("argue", f"{prompt}\n\nYour first answer:\n{answers[i]}\n\nTwo "
                           f"colleagues wrote:\n{others}\n\nWho's right? Think again, "
                           "and then write ANSWER and the number.", temperature=0.8)


def majority(answers):
    return Counter(map(number, answers)).most_common(1)[0][0]


if __name__ == "__main__":
    single = vote = debate = changed = 0
    for names, question, result in CASES:
        prompt, answers = first(names, question)
        after = list(argue(prompt, answers))
        single += sum(number(a) == result for a in answers)
        vote += majority(answers) == result
        debate += majority(after) == result
        changed += sum(number(a) != number(b) for a, b in zip(answers, after))
        print(f"{result:9,}  first {[number(a) for a in answers]}  then "
              f"{[number(a) for a in after]}", flush=True)
    print(f"\none agent    {single} of {3 * len(CASES)}, {tokens('vote') // 3:,} "
          "tokens for all cases")
    print(f"three vote   {vote} of {len(CASES)}, {tokens('vote'):,} tokens")
    print(f"three argue  {debate} of {len(CASES)}, {tokens():,} tokens, and "
          f"{changed} changed their mind")
