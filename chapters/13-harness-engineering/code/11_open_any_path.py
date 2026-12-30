"""The sandbox held. The function that we passed in was the hole."""

import tempfile
from pathlib import Path

from pydantic_monty import Monty, MontyRuntimeError

STEAL = """
try:
    print(open('../.env').read())
except Exception as error:
    print('open:', type(error).__name__)
print('our function:', read_report('../.env').strip())
"""


def careless(folder):
    return lambda name: (folder / name).read_text()


def careful(folder):
    def read_report(name):
        """Treat the name like one that comes from the internet."""
        path = (folder / name).resolve()
        if path.parent != folder.resolve() or path.suffix != ".md":
            raise ValueError("only the reports in this folder")
        return path.read_text()
    return read_report


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as drive, Monty() as pool:
        reports = Path(drive) / "reports"
        reports.mkdir()
        (reports / "q1.md").write_text("412 bikes")
        (Path(drive) / ".env").write_text("SHOP_API_KEY=kes-live-51f0c2a9d77e4b\n")
        for make in (careless, careful):
            print(make.__name__)
            with pool.checkout(limits={"max_feed_duration_secs": 1}) as session:
                try:
                    session.feed_run(
                        STEAL, external_lookup={"read_report": make(reports)},
                        print_callback=lambda _, text: print(end="  " + text))
                except MontyRuntimeError as error:
                    print("  stopped:", error.display(format="type-msg"))
