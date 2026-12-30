"""The same chat, remembered in four ways: tokens against right answers."""

import os
import sys
from pathlib import Path

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from conversation import QUESTIONS, TURNS, messages  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
SYSTEM = "You are an invoicing assistant. If you don't know something, say so."
KEEP = 4  # recent turns that stay word for word


def ask(messages, max_tokens=60, num_ctx=8192):
    reply = litellm.completion(model=MODEL, messages=messages, temperature=0,
                               max_tokens=max_tokens, timeout=300, num_ctx=num_ctx)
    return reply.choices[0].message.content, reply.usage.prompt_tokens


def everything(turns):
    return "", turns


def recent_only(turns):
    return "", turns[-KEEP:]


def transcript(turns):
    return "\n".join(f"User: {u}\nAssistant: {a}" for u, a in turns)


def summary(turns):
    prompt = "Summarize this chat for the assistant who takes over. At most 80 words."
    text, _ = ask([{"role": "user", "content":
                    f"{prompt}\n\n{transcript(turns[:-KEEP])}"}], max_tokens=160)
    return f"\nEarlier in this chat: {text}", turns[-KEEP:]


def facts(turns):
    prompt = ("List the lasting facts about the user and their wishes, one per line. "
              "If something changed, keep only the newest. No single invoices.")
    text, _ = ask([{"role": "user", "content":
                    f"{prompt}\n\n{transcript(turns[:-KEEP])}"}], max_tokens=160)
    return f"\nWhat you know about the user:\n{text}", turns[-KEEP:]


if __name__ == "__main__":
    print(f"{len(TURNS)} turns, then {len(QUESTIONS)} questions")
    print("memory             tokens   right   missed")
    wrong = []
    for memory in (everything, recent_only, summary, facts):
        notes, kept = memory(TURNS)
        start = [{"role": "system", "content": SYSTEM + notes}] + messages(kept)
        missed, tokens = [], 0
        for question, answer in QUESTIONS:
            text, tokens = ask(start + [{"role": "user", "content": question}])
            if answer.lower() not in text.lower():
                missed.append(answer)
                wrong.append((memory, question, " ".join(text.split())))
        name, right = memory.__name__.replace("_", " "), len(QUESTIONS) - len(missed)
        print(f"{name:17} {tokens:7} {right:7}   {', '.join(missed)}", flush=True)
    print("\nwith the summary:")
    for memory, question, text in wrong:
        if memory is summary:
            print(f"  {question}\n    {text}")
