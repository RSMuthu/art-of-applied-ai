"""The copilot gets a key and a budget. It doesn't know which model answers."""

import asyncio
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

GATEWAY = Path(__file__).resolve().parents[2] / "20-model-deployment" / "project"
BUDGET, PORT = "0.0004", "8765"  # dollars a month, so that we see how it ends
TICKETS = ["How do I add my company logo to the invoice template?",
           "Can I import my client list from a CSV file?",
           "What's the difference between a draft and a pending invoice?"]


def start(folder):
    env = os.environ | {"GATEWAY_DB": f"{folder}/gateway.db"}
    made = subprocess.run(
        [sys.executable, "-m", "ai_gateway.keys", "support-copilot", BUDGET],
        cwd=GATEWAY, env=env, check=True, capture_output=True, text=True)
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "ai_gateway.app:app", "--port", PORT],
        cwd=GATEWAY, env=env, stdout=open(f"{folder}/log", "w"),
        stderr=subprocess.STDOUT)
    for _ in range(300):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{PORT}/metrics", timeout=2)
            return server, made.stdout.split()[-1]
        except OSError:
            time.sleep(0.2)
    raise SystemExit("the gateway doesn't start")


async def main(folder):
    from world import one, world  # now, because it reads the variables below
    async with world(alone=100) as desk:
        for text in TICKETS:
            ticket = await one(desk, text)
            print(f"{ticket['status']:9} {text}\n          {ticket['why'] or '-'}")
    print("\nwhat the gateway has seen")
    for line in Path(folder, "log").read_text().splitlines():
        if line.startswith("support-copilot") or '" 429' in line:
            print(" ", line.split(" - ")[-1].removeprefix("support-copilot "))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        server, key = start(folder)
        os.environ |= {"COURSE_MODEL": "openai/fast", "TRIAGE_MODEL": "openai/fast",
                       "OPENAI_API_BASE": f"http://127.0.0.1:{PORT}/v1",
                       "OPENAI_API_KEY": key}
        try:
            asyncio.run(main(folder))
        finally:
            server.terminate()
