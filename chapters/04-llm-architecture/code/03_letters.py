"""Count letters in words the model only sees in pieces."""

import os

import httpx

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b").split("/", 1)[-1]
OLLAMA = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
WORDS = {"strawberry": "r", "invoice": "i", "bookkeeping": "e", "mississippi": "s",
         "accommodation": "c", "reimbursement": "e", "receivable": "e",
         "outstanding": "n"}


def chat(question):
    body = {"model": MODEL, "messages": [{"role": "user", "content": question}],
            "stream": False, "logprobs": True,
            "options": {"num_predict": 12, "temperature": 0, "num_ctx": 4096}}
    reply = httpx.post(f"{OLLAMA}/api/chat", json=body, timeout=120)
    reply.raise_for_status()
    return reply.json()


if __name__ == "__main__":
    print("word            pieces              letter  python  model  spelled out")
    for word, letter in WORDS.items():
        echo = chat(f"Repeat this word exactly, and nothing else: {word}")
        pieces = "|".join(t["token"] for t in echo["logprobs"])
        answers = [
            chat(f"How many times does the letter {letter} occur in this word: "
                 f"{shown}? Reply with the number only.")["message"]["content"]
            for shown in (word, " ".join(word))]
        print(f"{word:15} {pieces:19} {letter:6}  {word.count(letter):6}  "
              f"{answers[0]:>5}  {answers[1]:>11}")
