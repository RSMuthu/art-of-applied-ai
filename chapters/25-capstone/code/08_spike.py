"""Game day 3. Twelve tickets in one second, through the real web service."""

import os
import tempfile
import time

from fastapi.testclient import TestClient
from world import INES

QUESTIONS = ["How do I add a logo?", "Where are the overdue invoices?",
             "Can I import clients from CSV?", "How do I issue a credit note?"]


def main():
    with tempfile.TemporaryDirectory() as folder:
        os.environ |= {"COPILOT_DATA": folder, "MAIL_KEY": "m", "SUPPORT_KEY": "s"}
        from support_copilot import app
        with TestClient(app.app) as client:
            client.post("/tickets", headers={"X-Key": "m"},  # loads the model
                        json={"sender": INES, "text": QUESTIONS[0]})
            wait(client, 1)
            start = time.perf_counter()
            for n in range(12):
                client.post("/tickets", headers={"X-Key": "m"}, json={
                    "sender": INES, "text": QUESTIONS[n % 4]}).raise_for_status()
            print(f"12 tickets taken in {time.perf_counter() - start:.2f} s")
            for n in (1, 6, 12):
                wait(client, n + 1)
                print(f"{n:2} have a draft after {time.perf_counter() - start:4.0f} s")


def wait(client, n):
    while len(client.get("/waiting", headers={"X-Key": "s"}).json()) < n:
        time.sleep(0.5)


if __name__ == "__main__":
    main()
