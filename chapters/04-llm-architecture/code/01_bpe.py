"""A tokenizer from scratch: keep gluing together the pair that occurs most often."""

import re
from collections import Counter
from pydoc_data.topics import topics  # Python's own manual, half a million characters

MERGES = 1000


def glue(parts, pair):
    out = []
    for part in parts:
        if out and (out[-1], part) == pair:
            out[-1] += part
        else:
            out.append(part)
    return out


def learn(text, merges=MERGES):
    words = Counter(re.findall(r" ?[A-Za-z]+|\d|[^A-Za-z\d]", text))
    split = {word: list(word) for word in words}
    rules = []
    for _ in range(merges):
        pairs = Counter()
        for word, count in words.items():
            for pair in zip(split[word], split[word][1:]):
                pairs[pair] += count
        best = max(pairs, key=pairs.get)
        rules.append(best)
        for word, parts in split.items():
            if best[1] in parts:
                split[word] = glue(parts, best)
    return rules


def encode(text, rules):
    parts = list(text)
    for rule in rules:
        parts = glue(parts, rule)
    return parts


if __name__ == "__main__":
    text = "\n".join(topics.values())
    rules = learn(text)
    print(f"{len(text):,} characters, {len(rules):,} rules")
    print("first rules: ", "  ".join(repr(a + b) for a, b in rules[:8]))
    print("last rules:  ", "  ".join(repr(a + b) for a, b in rules[-5:]), "\n")
    for line in ("the function returns a value", "the invoice is overdue",
                 "die Rechnung ist überfällig", "strawberry", "12345 + 678"):
        parts = encode(line, rules)
        print(f"{len(line):3} letters, {len(parts):3} tokens:  {'|'.join(parts)}")
