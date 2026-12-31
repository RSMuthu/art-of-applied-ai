"""Seven trainings in Ollama. What do 4 bits cost, and what do the marks from memory?"""

import shutil
import subprocess
from importlib import import_module

from small import EXAM, ask_all, only, score, soup, tune, tuned

another, ollama = import_module("15_another_day"), import_module("08_into_ollama")
FROM_MEMORY = import_module("09_wrong_template").FROM_MEMORY + ollama.STOP
NAME = "llama-triage-day"

if __name__ == "__main__":
    ollama.FOLDER /= "days"  # so the model from 08 stays as it is
    chats = [only(ticket["text"]) for ticket in EXAM]
    print(f"right, of {len(EXAM)}   in Python   8 bits   4 bits   8 bits, from memory")
    for day in range(24, 31):
        base = another.fixed(f"{day} Dec 2026")
        tune("day", "more.jsonl", base=str(base))
        right = [score(ask_all(*tuned("day", base), chats)[0])]
        shutil.rmtree(ollama.FOLDER, ignore_errors=True)
        ollama.FOLDER.mkdir(parents=True)
        soup("merge", "--backend", "mlx", "--adapter", "./adapters/day",
             "--output", "./merged/days/triage", "--dequantize")
        for bits, marks in (("int8", ollama.template()), ("int4", ollama.template()),
                            ("int8", FROM_MEMORY)):
            ollama.create(NAME, marks, bits)
            right.append(ollama.exam(f"ollama_chat/{NAME}", chats)[0])
        print(f"{day} Dec 2026 {right[0]:11} {right[1]:8} {right[2]:8} {right[3]:21}",
              flush=True)
    shutil.rmtree(ollama.FOLDER)
    subprocess.run(["ollama", "rm", NAME], check=True, capture_output=True)
