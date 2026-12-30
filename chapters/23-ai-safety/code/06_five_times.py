"""Ask five times. If the answers differ, the model is guessing, and we can say so."""

import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from kestrel import ask  # noqa: E402

QUESTIONS = {
    "What is the capital of Australia?": "canberra",
    "What is the capital of Kyrgyzstan?": "bishkek",
    "What is the capital of Burkina Faso?": "ouagadougou",
    "What is the capital of Palau?": "ngerulmud",
    "What is the atomic number of iron?": "26",
    "What is the atomic number of tungsten?": "74",
    "What is the atomic number of hafnium?": "72",
    "What is the atomic number of thulium?": "69",
    "In which year was the first Tour de France?": "1903",
    "In which year was the first Giro d'Italia?": "1909",
    "In which year was the first Vuelta a Espana?": "1935",
    "In which year was the first Paris-Roubaix race?": "1896",
    "Who won the Tour de France in 1969?": "merckx",
    "Who won the Tour de France in 1997?": "ullrich",
    "Who won the Tour de France in 2008?": "sastre",
    "Who won the Tour de France in 1988?": "delgado",
    "Who won the Tour de France in 1958?": "gaul",
    "Who won the Tour de France in 1937?": "lapébie|lapebie",
    "Who won the Tour de France in 1926?": "buysse",
    "Who won the Giro d'Italia in 1950?": "koblet"}
FORM = "Reply with the name or the number only."


def last_word(answer):
    """"Jan Ullrich." and "Ullrich" are the same answer."""
    return (re.findall(r"\w+", answer.lower()) or [""])[-1]


def five(question):
    """Five answers with some randomness, counted."""
    return Counter(last_word(ask(question, FORM, temperature=1, max_tokens=20))
                   for _ in range(5))


if __name__ == "__main__":
    runs = [(question, five(question)) for question in QUESTIONS]
    print("answer only if        right  wrong  I don't know   1 point     and -1")
    print("                                                 for right  for wrong")
    for least in (1, 3, 4, 5):
        tops = [(question, *said.most_common(1)[0]) for question, said in runs]
        given = [bool(re.search(QUESTIONS[q], word)) for q, word, n in tops
                 if n >= least]
        right, wrong = sum(given), len(given) - sum(given)
        name = "always" if least == 1 else f"{least} of 5 agree"
        print(f"{name:20} {right:6} {wrong:6} {len(runs) - len(given):13} "
              f"{right:11} {right - wrong:10}")
    print("\nwhere the five don't agree")
    for question, said in runs:
        if len(said) > 1:
            print(f"  {question} {', '.join(f'{n} x {w}' for w, n in said.items())}")
