"""What Llama 3.1 counts: the same sentence in seven languages, and other surprises."""

import os

import httpx

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b").split("/", 1)[-1]
OLLAMA = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")


def count(text):
    """raw=True skips the chat template. Llama puts one marker in front of any text."""
    body = {"model": MODEL, "prompt": text, "raw": True, "stream": False,
            "options": {"num_predict": 1, "num_ctx": 4096}}
    reply = httpx.post(f"{OLLAMA}/api/generate", json=body, timeout=120)
    reply.raise_for_status()
    return reply.json()["prompt_eval_count"] - 1


LANGUAGES = {
    "English": "Your invoice is overdue. Please pay it by Friday.",
    "Spanish": "Su factura está vencida. Por favor, páguela antes del viernes.",
    "German": "Ihre Rechnung ist überfällig. Bitte bezahlen Sie sie bis Freitag.",
    "Chinese": "您的发票已逾期。请在星期五之前付款。",
    "Arabic": "فاتورتك متأخرة. يرجى دفعها بحلول يوم الجمعة.",
    "Hindi": "आपका चालान बकाया है। कृपया शुक्रवार तक इसका भुगतान करें।",
    "Tamil": "உங்கள் விலைப்பட்டியல் தாமதமாகிவிட்டது. வெள்ளிக்கிழமைக்குள் செலுத்தவும்.",
}
OTHERS = {
    "a word": " invoice",
    "in capitals": " INVOICE",
    "with a typo": " invioce",
    "strawberry": "strawberry",
    "a number": "1234567890",
    "an id": "INV-2026-00417",
    "a uuid": "3f2b8c1e-9d4a-4e57-b6f0-2a7c5d8e1f93",
    "json": '{"client": "Acme", "days_late": 12}',
    "same as yaml": "client: Acme\ndays_late: 12",
}

if __name__ == "__main__":
    english = count(LANGUAGES["English"])
    for name, text in LANGUAGES.items():
        n = count(text)
        print(f"{name:8} {len(text):3} characters  {n:3} tokens  {n / english:.1f}x")
    print()
    for name, text in OTHERS.items():
        print(f"{name:13} {len(text):3} characters  {count(text):3} tokens")
