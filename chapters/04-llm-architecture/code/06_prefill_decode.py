"""Two speeds: reading the prompt, and writing the answer."""

import os

import httpx

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b").split("/", 1)[-1]
OLLAMA = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
LINE = "Invoice {n}: client {n}, amount {n}00 dollars, paid on time.\n"


def ask(prompt, words=50):
    body = {"model": MODEL, "prompt": prompt, "stream": False,
            "options": {"num_predict": words, "temperature": 0, "num_ctx": 16384}}
    reply = httpx.post(f"{OLLAMA}/api/generate", json=body, timeout=600)
    reply.raise_for_status()
    return reply.json()


def report(name, prompt):
    r = ask(prompt)
    read, wrote = r["prompt_eval_duration"] / 1e9, r["eval_duration"] / 1e9
    known = r.get("prompt_eval_cached_count", 0)
    fresh = r["prompt_eval_count"] - known
    print(f"{name:22} {r['prompt_eval_count']:6,}  {known:6,}  {read:6.2f} s  "
          f"{fresh / read:7,.0f}  {wrote:6.2f} s  {r['eval_count'] / wrote:5.0f}")


if __name__ == "__main__":
    ask("Hello", 1)  # load the model first
    print("prompt                 tokens  cached  reading  per sec  writing  per sec")
    for lines in (10, 100, 500):
        table = "".join(LINE.format(n=n) for n in range(lines, 2 * lines))
        report(f"{lines} invoices", f"{table}\nSummarize this list.")
    report("same list, new question", f"{table}\nWhich client paid the most?")
    report("new first line", f"Today is Monday.\n{table}\nSummarize this list.")
