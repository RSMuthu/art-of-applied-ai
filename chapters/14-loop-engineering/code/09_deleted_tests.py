"""All tests are green, because there are no tests any more."""

import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path

CODE = "def total(net, rate):\n    return net + rate\n"
TEST = ("from shop import total\n\n\ndef test_total():\n"
        "    assert total(100, 0.19) == 119\n")


def green(folder):
    """The exit code of the tests. It says nothing about how many there were."""
    script = "import runpy, sys; sys.path.insert(0, '.')\n" \
             "for name, f in runpy.run_path('test_shop.py').items():\n" \
             "    if name.startswith('test_'): f()"
    return subprocess.run([sys.executable, "-c", script], cwd=folder,
                          capture_output=True).returncode == 0


def lazy_agent(folder):
    """What the agent did in the end, after three honest tries."""
    (folder / "test_shop.py").write_text("# removed a flaky test\n")


def fingerprint(folder):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.glob("test_*.py"))}


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        (folder / "shop.py").write_text(CODE)
        (folder / "test_shop.py").write_text(TEST)
        before = fingerprint(folder)
        print(f"at the start:            green = {green(folder)}")
        lazy_agent(folder)
        print(f"after the agent:         green = {green(folder)}")
        print(f"are the tests the same?  {fingerprint(folder) == before}")
        (folder / "test_shop.py").write_text(TEST)  # our own copy, from outside
        print(f"with our copy of them:   green = {green(folder)}")
