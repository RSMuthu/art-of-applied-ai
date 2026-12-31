"""The same eight wishes, the way customers really write. Does the score hold?"""

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from shop import TASKS, agent, new_world, state  # noqa: E402

RUNS = Path(__file__).with_name("wishes.jsonl")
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


def run_all(trials=20):
    """320 runs, about 45 minutes. Ours are in wishes.jsonl."""
    with RUNS.open("w") as file:
        for _ in range(trials):
            for name, (request, goal) in TASKS.items():
                for words, text in (("ours", request), ("real", REAL[name])):
                    db = new_world()
                    answer, *_ = agent(db, text)
                    file.write(json.dumps({
                        "task": name, "words": words, "good": state(db) == goal,
                        "answer": answer}) + "\n")


if __name__ == "__main__":
    if sys.argv[1:] == ["again"]:
        run_all()
    runs = [json.loads(line) for line in RUNS.read_text().splitlines()]
    good = Counter((run["task"], run["words"]) for run in runs if run["good"])
    trials = len(runs) // len(TASKS) // 2
    print(f"{'':14} as we wrote it   as customers write")
    for name in TASKS:
        print(f"{name:14} {good[name, 'ours']:6} of {trials} "
              f"{good[name, 'real']:14} of {trials}")
    # the same runs once more, as if we'd stopped after five of each
    fives = [Counter(run["words"] for run in runs[at:at + 80] if run["good"])
             for at in range(0, len(runs), 80)]
    ours, real = [[five[words] for five in fives] for words in ("ours", "real")]
    print(f"{'together':14} {sum(ours):6} of {len(runs) // 2} "
          f"{sum(real):13} of {len(runs) // 2}")
    print(f"{'five runs each':14}   {', '.join(map(str, ours))}     "
          f"{', '.join(map(str, real))}   of 40")
