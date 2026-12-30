"""Which files of chapters 1 to 10 reach a model without using the gateway?"""

import ast
from collections import Counter
from pathlib import Path

CHAPTERS = Path(__file__).parents[2]
SDKS = {"openai", "anthropic", "ollama", "mistralai", "google", "cohere"}
ADDRESSES = ("/api/chat", "/api/generate", "api.openai.com", "api.anthropic.com")


def doors(source):
    """The ways out of one file: "gateway", or the names of the side doors."""
    found = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            names = [node.module or ""]
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            found |= {a for a in ADDRESSES if a in node.value}
            continue
        else:
            continue
        tops = {name.split(".")[0] for name in names}
        found |= tops & SDKS | ({"gateway"} if "litellm" in tops else set())
    return found


if __name__ == "__main__":
    count, side = Counter(), {}
    for path in sorted(CHAPTERS.glob("*/code/*.py")) + sorted(
            CHAPTERS.glob("*/project/*/*.py")):
        if path.relative_to(CHAPTERS).parts[0][:2] > "10" or "tests" in path.parts:
            continue
        for door in doors(path.read_text()):
            count[door] += 1
            if door != "gateway":
                side.setdefault(str(path.relative_to(CHAPTERS))[:2] + "/" + path.name,
                                set()).add(door)
    print(f"{count['gateway']} files use the gateway library")
    print(f"{len(side)} files have a side door")
    for name, found in side.items():
        print(f"  {name:28} {', '.join(sorted(found))}")
