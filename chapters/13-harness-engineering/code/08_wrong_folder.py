"""Somebody says: clean up the old exports. Which folder does the tool clean?"""

import shutil
import tempfile
from pathlib import Path


def drive(folder):
    for name in ("exports/2024/a.csv", "exports/2024/b.csv", "exports/2026/c.csv",
                 "contracts/lease.pdf"):
        path = Path(folder) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x")
    return Path(folder)


def delete_folder(root, path):
    """As it was: it does what it's told."""
    shutil.rmtree(root / path)
    return "deleted"


def to_trash(root, path, limit=10):
    """Only inside the drive, only a few files, and only into the trash."""
    full = (root / path).resolve()
    if full == root.resolve() or not full.is_relative_to(root.resolve()):
        raise PermissionError(f"{path!r} isn't a folder on this drive")
    files = [p for p in full.rglob("*") if p.is_file()]
    if len(files) > limit:
        raise PermissionError(f"{len(files)} files at once, ask a person")
    trash = root / ".trash" / full.relative_to(root.resolve())
    trash.parent.mkdir(parents=True, exist_ok=True)
    full.rename(trash)
    return f"{len(files)} files moved to the trash"


if __name__ == "__main__":
    for tool in (delete_folder, to_trash):
        print(tool.__name__)
        for path in ("exports/2024", ""):  # an empty path means the whole drive
            with tempfile.TemporaryDirectory() as folder:
                root = drive(folder)
                try:
                    said = tool(root, path)
                except PermissionError as error:
                    said = f"refused: {error}"
                left = sum(p.is_file() and ".trash" not in p.parts
                           for p in Path(folder).rglob("*"))
                print(f"  {path!r:15} {said}, {left} of 4 files left")
