"""Nobody deployed anything, and since Tuesday the labels are worse."""

import importlib
import os

import desk
import httpx

OLLAMA = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
NAME = "helpdesk-prod"  # like a provider's name without a date
gate = importlib.import_module("07_gate")
NIGHTS = ("Sunday", "Monday", "Tuesday", "Wednesday")


def point_to(model):
    """What a provider does when it puts another model behind the same name."""
    httpx.post(f"{OLLAMA}/api/copy", timeout=30,
               json={"source": model, "destination": NAME}).raise_for_status()


if __name__ == "__main__":
    desk.MODEL, prompt = f"ollama_chat/{NAME}", desk.triage.load_prompt("v2")
    tickets, before = desk.TICKETS[:30], None
    print("night       right     changed since last night")
    try:
        for night in NIGHTS:
            point_to("llama3.1:8b" if night in NIGHTS[:2] else "mistral")
            labels = {t["id"]: gate.ask(prompt, t["text"]) for t in tickets}
            right = sum(labels[t["id"]] == [t["category"], t["urgency"]]
                        for t in tickets)
            changed = sum(labels[i] != before[i] for i in labels) if before else 0
            print(f"{night:10} {right:3} of {len(tickets)} {changed:8}"
                  f"{'   ask why, today' if changed > 3 else ''}", flush=True)
            before = labels
    finally:
        httpx.request("DELETE", f"{OLLAMA}/api/delete", timeout=30,
                      json={"model": NAME})
