"""Eight readers at the same time, and one of them never comes back."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from trip import HOUSES, ORDER, House, fits, model  # noqa: E402

broken = {"lake-house": 1, "farmhouse": 99}  # so many times the page doesn't load


def open_page(name):
    """The website of the house. Real pages have bad days, too."""
    if broken.get(name, 0) > 0:
        broken[name] -= 1
        raise TimeoutError("the page doesn't load")
    return (HOUSES / f"{name}.md").read_text()


def read(name, tries=2):
    for left in range(tries - 1, -1, -1):
        try:
            page = open_page(name)
            break
        except TimeoutError as error:
            print(f"  {name}: {error}, {left} tries left")
            if not left:
                raise
    return model().with_structured_output(House).invoke(ORDER + page)


def gather(names, at_once=4):
    """What came back, and what didn't. One failure doesn't cost us the others."""
    found, missing = [], {}
    with ThreadPoolExecutor(at_once) as pool:
        jobs = {name: pool.submit(read, name) for name in names}
    for name, job in jobs.items():
        try:
            found.append(job.result())
        except Exception as error:
            missing[name] = str(error)
    return found, missing


if __name__ == "__main__":
    names = [path.stem for path in sorted(HOUSES.glob("*.md"))]
    found, missing = gather(names)
    print(f"\nread: {len(found)} of {len(names)}")
    print(f"fits: {', '.join(h.name for h in found if fits(h)) or 'none of them'}")
    for name, why in missing.items():
        print(f"not checked: {name} ({why})")
