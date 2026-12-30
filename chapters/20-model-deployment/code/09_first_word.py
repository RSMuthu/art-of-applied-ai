"""When is the first word there, and when is the last one? Two different clocks."""

import os
import time

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
RULES = "You help the customers of a bike shop. Answer in one short sentence.\n"
PAGES = "\n".join(f"Bike {n}: frame {n % 9 + 48} cm, {n % 5 + 7} gears, {n * 7 + 400} "
                  f"euros, {n % 6} in stock." for n in range(1, 121))


def clocks(system, question, most):
    """Seconds until the first piece of text, and until the last one."""
    local = {"num_ctx": 8192} if MODEL.startswith("ollama") else {}
    start, first = time.perf_counter(), None
    for part in litellm.completion(
            model=MODEL, temperature=0, max_tokens=most, timeout=300, stream=True,
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": question}], **local):
        if part.choices[0].delta.content and first is None:
            first = time.perf_counter() - start
    return first, time.perf_counter() - start


if __name__ == "__main__":
    clocks(RULES, "Hello!", 5)  # the model is loaded now
    ask, long = "How many gears does bike 7 have?", "Describe a city bike in detail."
    print("                                      first word   last word")
    for name, system, question, most in [
            ("a short prompt, a short answer", RULES, "Do I need a lamp at night?", 40),
            ("3,000 tokens of price list in it", RULES + PAGES, ask, 40),
            ("the same list, another question", RULES + PAGES,
             "How much is bike 90?", 40),
            ("the question before the list", f"{long}\n{RULES + PAGES}", ask, 40),
            ("a short prompt, a long answer", "You love bikes.", long, 300)]:
        first, last = clocks(system, question, most)
        print(f"{name:36}{first:10.1f} s{last:10.1f} s", flush=True)
