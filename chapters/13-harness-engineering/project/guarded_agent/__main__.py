"""uv run python -m guarded_agent FOLDER "What to do" [by_hand | weaver | by_code]"""

import asyncio
import os
import sys


def ask(name, arguments):
    print(f"\n{name}: {arguments}")
    return input("Allow it? [y/N] ").strip().lower() == "y"


def main():
    if len(sys.argv) < 3 or not os.path.isdir(sys.argv[1]):
        sys.exit(__doc__)
    os.environ["GUARDED_DRIVE"] = sys.argv[1]
    task, way = sys.argv[2], (sys.argv[3:] or ["weaver"])[0]
    if way == "weaver":
        from guarded_agent import weaver
        result = asyncio.run(weaver.run(task, ask))
        print(result.output or f"Stopped: {result.error.message}")
        print(f"[{result.status.value}, {result.usage.total_tokens:,} tokens]")
    elif way == "by_hand":
        from guarded_agent import by_hand
        text, spent, trace = by_hand.run(task, ask)
        print("\n".join(trace), text, f"[{spent:,} tokens]", sep="\n")
    elif way == "by_code":
        from guarded_agent import by_code
        answer, spent, code = by_code.run(task)
        print(code, answer, f"[{spent:,} tokens]", sep="\n")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
