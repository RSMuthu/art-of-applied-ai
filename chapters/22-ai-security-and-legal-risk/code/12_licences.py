"""Which licences are in the packages that we ship? Python knows most of them."""

from collections import Counter, defaultdict
from importlib.metadata import distributions

FAMILIES = [("asks you to share your code", ("AGPL", "GPL", "GENERAL PUBLIC")),
            ("asks you to share your changes", ("LGPL", "LESSER", "MPL", "MOZILLA")),
            ("asks for its notice", ("MIT", "BSD", "APACHE", "ISC", "PSF", "PYTHON",
                                     "HPND", "UNLICENSE", "ZLIB", "0BSD", "CC0"))]


def licence(meta):
    """Three places, from the new one to the old ones."""
    kinds = [c.split(" :: ")[-1] for c in meta.get_all("Classifier", [])
             if c.startswith("License ::")]
    return meta.get("License-Expression") or ", ".join(kinds) or (
        meta.get("License") or "").split("\n")[0][:60]


def family(text):
    for name, words in (FAMILIES[1], FAMILIES[0], FAMILIES[2]):  # LGPL before GPL
        if any(word in text.upper() for word in words):
            return name
    return "somebody has to look"


if __name__ == "__main__":
    groups = defaultdict(dict)
    for package in distributions():
        text = licence(package.metadata)
        groups[family(text)][package.metadata["Name"]] = text or "nothing written down"
    print(f"{sum(map(len, groups.values()))} packages")
    for name, found in sorted(groups.items(), key=lambda g: -len(g[1])):
        print(f"\n{name}: {len(found)}")
        if name == "asks for its notice":
            common = Counter(found.values()).most_common(3)
            print("  mostly " + ", ".join(f"{text} ({n})" for text, n in common))
            continue
        for package, text in sorted(found.items(), key=lambda f: f[0].lower()):
            print(f"  {package:24}{text}")
