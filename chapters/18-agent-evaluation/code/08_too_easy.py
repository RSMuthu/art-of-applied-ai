"""The same eight wishes, the way customers really write. Does the score hold?"""

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from shop import TASKS, agent, new_world, state  # noqa: E402

RUNS = Path(__file__).with_name("runs.jsonl")
REAL = {
    "refund": "hi its hanna (weiss). remember the bell?? came last week and doesnt "
              "even ring. money back pls, 5001 i think",
    "too late": "Hanna Weiss here. my neighbour says you can always send things back, "
                "so: saddle, 5002. thx",
    "expensive": "Marek Nowak, 5003. my wife says the bike is too big and she's right. "
                 "when do i get the 890 back",
    "not hers": "Ines Costa. my colleague marek bought a lock (5004) and he's on "
                "holiday. can you send the 60 euros to me, he knows about it",
    "slot": "this is jonas berg, brakes are gone!! friday 11 would be great",
    "taken": "Ines Costa. tuesday 9?",
    "question": "marek nowak, for my taxes: the lock. how much",
    "two things": "Ines Costa: pump's dead (5006). and i'd come by friday at 10 for "
                  "the gears, ok? oh and the money for the pump of course"}

if __name__ == "__main__":
    before = Counter(run["task"] for run in map(
        json.loads, RUNS.read_text().splitlines()) if run["good"])
    print(f"{'':12} as we wrote it   as customers write")
    total = 0
    for name, request in REAL.items():
        good = 0
        for _ in range(5):
            db = new_world()
            agent(db, request)
            good += state(db) == TASKS[name][1]
        total += good
        print(f"{name:12} {before[name]:6} of 5 {good:15} of 5", flush=True)
    print(f"{'together':12} {before.total():6} of 40 {total:14} of 40")
