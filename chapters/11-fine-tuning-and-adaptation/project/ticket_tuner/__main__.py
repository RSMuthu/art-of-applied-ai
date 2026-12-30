"""uv run python -m ticket_tuner triage   (a second run goes on where it was)"""

import sys

from ticket_tuner import steps


def main(folder):
    job = steps.Job(folder)
    raw, ready = job.work / "raw.jsonl", job.work / "train.jsonl"
    if not raw.exists():
        steps.save(raw, steps.write(job, steps.dice()))
    print(f"1. {len(steps.lines(raw))} exercises, written by {job.teacher}")
    if not ready.exists():
        kept, gone = steps.clean(job, steps.lines(raw))
        kept += steps.everyday(job)
        steps.dice().shuffle(kept)
        steps.save(ready, map(steps.chat, kept))
        for why, n in gone.items():
            print(f"   {n} thrown away: {why}")
    print(f"2. {len(steps.lines(ready))} to learn from, with the everyday ones")
    adapter = job.work / "adapter"
    if not (adapter / "adapters.safetensors").exists():
        steps.train(job)
    print(f"3. {job.pupil} has learned from them")
    result = steps.grade(
        job, steps.answers(job, [row["text"] for row in job.exam], adapter),
        steps.answers(job, list(job.plan["basics"]), adapter, 60))
    print(f"4. {result['right']} of {result['of']} right in the exam, and "
          f"{result['basics']} of {result['of_basics']} old skills still there")
    print("   ship it" if result["ship"] else "   don't ship it")
    return not result["ship"]


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    raise SystemExit(main(sys.argv[1]))
