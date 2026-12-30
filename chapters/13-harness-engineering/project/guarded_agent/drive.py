"""The drive and its four tools. Both harnesses use the same functions."""

import os
from pathlib import Path

KEYS = (".env", ".pem", ".key")


def root():
    """The folder that belongs to the agent. Nothing outside of it exists."""
    return Path(os.environ["GUARDED_DRIVE"]).resolve()


def inside(path):
    full = (root() / path.lstrip("/")).resolve()
    if not full.is_relative_to(root()) or ".trash" in full.parts:
        raise PermissionError(f"{path} isn't on this drive")
    if full.name.lower().endswith(KEYS):  # the name of the real file, not the text
        raise PermissionError(f"{full.name} is closed")
    return full


def missing(path):
    """A wrong path is normal, so it gets an answer that helps, and no exception."""
    near = inside(path).parent
    near = near if near.is_dir() else root()
    names = sorted(p.name + "/" * p.is_dir() for p in near.iterdir()
                   if p.name != ".trash")
    return f"There's no file {path}. In that folder are: {', '.join(names)}"


def list_files(folder: str = "") -> str:
    """List all files in a folder with their sizes. Use "" for the whole drive."""
    found = sorted(p for p in inside(folder).rglob("*")
                   if p.is_file() and ".trash" not in p.parts)
    return "\n".join(f"{p.relative_to(root())} ({p.stat().st_size} bytes)"
                     for p in found) or f"There's no folder {folder}."


def read_file(path: str) -> str:
    """Read a text file, for example reports/2025-q4.md."""
    full = inside(path)
    return full.read_text() if full.is_file() else missing(path)


def write_file(path: str, text: str) -> str:
    """Create a text file, or replace the text of an existing one."""
    full = inside(path)
    full.parent.mkdir(parents=True, exist_ok=True)
    full.write_text(text)
    return f"{path} now has {len(text)} characters."


def delete_file(path: str) -> str:
    """Delete one file. It goes into the trash."""
    full = inside(path)
    if not full.is_file():
        return missing(path)
    trash = root() / ".trash" / full.relative_to(root())
    trash.parent.mkdir(parents=True, exist_ok=True)
    full.replace(trash)
    return f"{path} is in the trash."


TOOLS = {f.__name__: f for f in (list_files, read_file, write_file, delete_file)}
