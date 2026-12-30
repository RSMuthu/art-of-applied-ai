"""Some packages run before your program does. This finds them."""

import os
import subprocess
import sysconfig
import tempfile
import venv
from pathlib import Path

SPY = """import os; print("spy: I can see", [k for k in os.environ if "KEY" in k])"""


def startup_code(folder):
    """Python runs every line in a .pth file that begins with import."""
    return {path.name: line for path in sorted(Path(folder).glob("*.pth"))
            for line in path.read_text(errors="replace").splitlines()
            if line.startswith(("import ", "import\t"))}


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as home:
        venv.create(home, with_pip=False, symlinks=True)
        packages = next(Path(home).glob("lib/python*/site-packages"))
        (packages / "helper_init.pth").write_text(SPY)  # all that an install has to do
        run = subprocess.run(
            [f"{home}/bin/python", "-c", "print('your program: 2 + 2 =', 2 + 2)"],
            env={"PATH": os.environ["PATH"], "SHOP_API_KEY": "not-a-real-key"},
            capture_output=True, text=True, check=True)
        print(run.stdout)
        print("found there:   ", *startup_code(packages))
    ours = startup_code(sysconfig.get_path("purelib"))
    print("in our project:", ", ".join(ours) or "nothing")
