"""Eight people ask at the same moment. Does it help to answer them together?"""

import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor

import httpx

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b").split("/", 1)[-1]
OUR_OWN = "127.0.0.1:11520"  # a second server, so yours keeps running as it is
THINGS = ["a saddle", "a chain", "a bell", "a pump", "a lamp", "a helmet", "a lock",
          "a basket"]


def ask(thing):
    """Seconds until the first token, until the last one, and how many there were."""
    body = {"model": MODEL, "prompt": f"Explain in 100 words how to choose {thing}.",
            "options": {"num_predict": 120, "temperature": 0, "num_ctx": 2048}}
    start, first, count = time.perf_counter(), None, 0
    with httpx.stream("POST", f"http://{OUR_OWN}/api/generate", json=body,
                      timeout=300) as reply:
        for _ in reply.iter_lines():
            first = first or time.perf_counter() - start
            count += 1
    return first, time.perf_counter() - start, count


def measure(seats):
    env = os.environ | {"OLLAMA_HOST": OUR_OWN, "OLLAMA_NUM_PARALLEL": str(seats)}
    server = subprocess.Popen(["ollama", "serve"], env=env, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):  # until it listens
            time.sleep(0.2)
            try:
                httpx.get(f"http://{OUR_OWN}")
                break
            except httpx.TransportError:
                pass
        ask("a bicycle")  # the model is loaded now
        start = time.perf_counter()
        with ThreadPoolExecutor(8) as people:
            answers = list(people.map(ask, THINGS))
        return answers, time.perf_counter() - start
    finally:
        server.terminate()
        server.wait(30)


if __name__ == "__main__":
    print("seats   first word, best and worst   each person's speed   all together")
    for seats in (1, 2, 4, 8):
        answers, seconds = measure(seats)
        firsts = sorted(first for first, _, _ in answers)
        speeds = [count / (end - first) for first, end, count in answers]
        print(f"{seats:5} {firsts[0]:12.1f} s {firsts[-1]:6.1f} s "
              f"{sum(speeds) / 8:18.0f} tokens/s "
              f"{sum(count for *_, count in answers) / seconds:7.0f} tokens/s",
              flush=True)
