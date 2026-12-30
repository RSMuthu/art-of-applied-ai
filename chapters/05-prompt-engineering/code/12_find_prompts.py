"""Production problem: nobody knows which prompt is running.

Lists every prompt defined in the Python files under a folder.

    uv run code/12_find_prompts.py [folder]    # defaults to this chapter's code/

A prompt here is an UPPER_CASE name assigned an expression with a string literal of
40 or more characters.
"""

import ast
import hashlib
import sys
from collections import defaultdict
from pathlib import Path

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent
seen = defaultdict(list)  # name -> [(file:line, fingerprint)]
for path in sorted(root.rglob("*.py")):
    source = path.read_text()
    for node in ast.parse(source).body:  # module level only: where prompts usually live
        target = node.targets[0] if isinstance(node, ast.Assign) else None
        if not (isinstance(target, ast.Name) and target.id.isupper()):
            continue
        texts = [
            n.value for n in ast.walk(node.value)
            if isinstance(n, ast.Constant) and isinstance(n.value, str)
        ]
        if max(map(len, texts), default=0) >= 40:
            segment = ast.get_source_segment(source, node.value)
            fingerprint = hashlib.sha256(segment.encode()).hexdigest()[:8]
            where = f"{path.relative_to(root)}:{node.lineno}"
            seen[target.id].append((where, fingerprint))

for name, places in sorted(seen.items()):
    for where, fingerprint in places:
        print(f"{name:<14} {where:<26} {fingerprint}")
total = sum(map(len, seen.values()))
files = {where.split(":")[0] for places in seen.values() for where, _ in places}
print(f"\n{total} prompt definitions in {len(files)} files.")
for name, places in seen.items():
    if len(places) > 1:
        same = len({f for _, f in places}) == 1
        verdict = "identical copies" if same else "and the copies differ"
        print(f"{name} is defined {len(places)} times, {verdict}.")
