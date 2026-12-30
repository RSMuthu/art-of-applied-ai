"""Text longer than the window: the front disappears, and nobody tells you."""

import os

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
FACT = "The door code for the archive is 4719.\n"
LINE = "Invoice {n} was paid on time by client {n}.\n"
QUESTION = "\nWhat is the door code for the archive? Reply with the code, or 'unknown'."


def look_for(text, window):
    reply = litellm.completion(
        model=MODEL, messages=[{"role": "user", "content": text + QUESTION}],
        temperature=0, max_tokens=20, num_ctx=window, timeout=300)
    answer = reply.choices[0].message.content
    return "found" if "4719" in answer else "lost", reply.usage.prompt_tokens


if __name__ == "__main__":
    print("invoices  window   tokens read   fact in front   fact at the end")
    for lines, window in ((50, 2048), (200, 2048), (200, 8192)):
        filler = "".join(LINE.format(n=n) for n in range(1000, 1000 + lines))
        front, read = look_for(FACT + filler, window)
        end, _ = look_for(filler + FACT, window)
        print(f"{lines:8}  {window:6}   {read:11,}   {front:13}   {end}")
