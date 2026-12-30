"""Well below the limit: the same question, with more and more rows to look through."""

import os
import random

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
WINDOW = 16384


def table(rows):
    dice = random.Random(rows)
    ids = dice.sample(range(1000, 9999), rows)
    return [(i, dice.randrange(100, 999), dice.choice(["paid", "open"])) for i in ids]


def ask(text, question):
    reply = litellm.completion(
        model=MODEL, messages=[{"role": "user", "content": f"{text}\n\n{question}"}],
        temperature=0, max_tokens=15, num_ctx=WINDOW, timeout=600)
    return reply.choices[0].message.content.strip(), reply.usage.prompt_tokens


if __name__ == "__main__":
    print("rows  tokens   find an amount   count the open ones")
    for rows in (10, 50, 200, 500):
        data = table(rows)
        text = "\n".join(f"invoice {i}: ${a}, {s}" for i, a, s in data)
        picked = data[::max(1, rows // 10)][:10]
        right = 0
        for i, amount, _ in picked:  # the table comes first, so Ollama reads it once
            answer, tokens = ask(text, f"What is the amount of invoice {i}? "
                                       "Reply with the amount only.")
            right += answer.strip("$.") == str(amount)
        guess, _ = ask(text, "How many invoices are open? Reply with the number only.")
        real = sum(s == "open" for *_, s in data)
        print(f"{rows:4}  {tokens:6,}   {right:2} of {len(picked)} right"
              f"      {guess} (really {real})", flush=True)
