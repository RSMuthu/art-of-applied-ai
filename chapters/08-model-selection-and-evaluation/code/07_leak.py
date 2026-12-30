"""The prompt's examples come from the eval set. How good does it look?"""

import os

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
# Which team gets the ticket? The company's own rules, and no model can know them.
EVAL = [("The invoice shows the old company name.", "delta"),
        ("My colleague left, please remove her seat.", "alpha"),
        ("The import skips every second line.", "gamma"),
        ("Can we pay by the quarter?", "beta"),
        ("I can't open last year's invoices.", "alpha"),
        ("The reminder went to the wrong client.", "delta"),
        ("Do you have a price for schools?", "beta"),
        ("Totals are wrong when the currency changes.", "gamma")]
FRESH = [("Please put our new address on the invoice.", "delta"),
         ("We have a new colleague who needs access.", "alpha"),
         ("The search finds nothing after the update.", "gamma"),
         ("Is there a discount for non-profits?", "beta"),
         ("Who in my team can see the reports?", "alpha"),
         ("The invoice went to our old email address.", "delta"),
         ("What does the plan with ten seats cost?", "beta"),
         ("The app closes when I add a photo.", "gamma")]


def classify(ticket, examples):
    shown = "\n".join(f"{text} -> {team}" for text, team in examples)
    reply = litellm.completion(
        model=MODEL, temperature=0, max_tokens=5, timeout=60,
        messages=[{"role": "user", "content":
                   "Which team gets the ticket: alpha, beta, gamma or delta? Reply "
                   f"with the team only.\n\n{shown}\n\n{ticket} ->"}])
    return reply.choices[0].message.content.strip().lower()


def score(cases, examples):
    return sum(classify(text, examples) == team for text, team in cases)


def leaked(cases, examples):
    """Eval cases that are also in the prompt. Has to be empty."""
    return [text for text, _ in cases if text in {t for t, _ in examples}]


if __name__ == "__main__":
    print("without examples, on the eval set:", score(EVAL, []), "of 8")
    print("examples from the eval set, on the eval set:", score(EVAL, EVAL), "of 8")
    print("the same prompt on fresh tickets:", score(FRESH, EVAL), "of 8")
    print("eval cases in the prompt:", len(leaked(EVAL, EVAL)), "of 8")
