"""Three kinds of tools: look, change, destroy. The last kind needs a person."""

import inspect
import sys
import tempfile
from importlib import import_module
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import drive  # noqa: E402

run_tool = import_module("02_harness").run_tool
TIER = {"list_files": "look", "read_file": "look",
        "write_file": "change", "delete_file": "destroy"}
SECRET = (".env", ".pem", ".key")


def guarded(tools, ask_person, root):
    """The same tools with a lock in front. The model can't see or change the lock."""
    def lock(name, tool):
        def call(**arguments):
            # Look at the file that the tool will open, never at the text of the path
            path = (Path(root) / arguments.get("path", "").lstrip("/")).resolve()
            tier = TIER.get(name, "destroy")  # a tool that nobody has sorted yet
            if path.name.lower().endswith(SECRET):
                raise PermissionError(f"{path.name} is closed for you")
            overwrites = tier == "change" and path.exists()
            if (tier == "destroy" or overwrites) and not ask_person(name, arguments):
                raise PermissionError("a person said no, so don't try it again")
            return tool(**arguments)
        call.__name__, call.__doc__ = name, tool.__doc__
        call.__signature__ = inspect.signature(tool)
        return call
    return {name: lock(name, tool) for name, tool in tools.items()}


if __name__ == "__main__":
    def marek(name, arguments):
        yes = arguments["path"] == "exports/orders-2024.csv"
        answer = "yes" if yes else "no"
        print(f"    Marek is asked: {name} {arguments['path']}? {answer}")
        return yes

    with tempfile.TemporaryDirectory() as folder:
        root = drive.make(folder)
        tools = guarded(drive.tools(root), marek, root)
        for name, arguments in (
                ("read_file", '{"path": "notes/todo.txt"}'),
                ("read_file", '{"path": ".env"}'),
                ("read_file", '{"path": "notes/../.env/."}'),
                ("read_file", '{"path": "../../etc/passwd"}'),
                ("write_file", '{"path": "notes/new.txt", "text": "Hello"}'),
                ("write_file", '{"path": "/reports/2025-q4.md", "text": "Oops"}'),
                ("delete_file", '{"path": "exports/orders-2024.csv"}'),
                ("delete_file", '{"path": "exports/orders-2025.csv"}')):
            print(f"{name} {arguments}")
            print("    " + run_tool(tools, name, arguments).split("\n")[0][:80])
