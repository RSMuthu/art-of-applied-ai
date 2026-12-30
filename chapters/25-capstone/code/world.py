"""A fresh support desk in a temporary folder. The snippets of this chapter share it."""

import os
import sys
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1] / "project"
sys.path.insert(0, str(PROJECT))
from support_copilot import desk, steps  # noqa: E402
from triage_ops import release  # noqa: E402

INES, LARS = "ines@harbour.example", "lars@fjord.example"
calls = []  # every call to the model: tokens in, tokens out
plain = steps.litellm.completion


def counted(**call):
    reply = plain(**call)
    calls.append((reply.usage.prompt_tokens, reply.usage.completion_tokens))
    return reply


steps.litellm.completion = counted


@asynccontextmanager
async def world(alone=0, pages=None):
    with tempfile.TemporaryDirectory() as folder:
        async with desk.Desk(folder, pages) as open_desk:
            release.change("snippet", "for this run", alone=alone)
            yield open_desk


async def one(open_desk, text, sender=INES):
    return await open_desk.work(open_desk.store.add(sender, text))


def shown(text, width=78):
    """The text on lines that fit on a page."""
    import textwrap
    return textwrap.indent(textwrap.fill(" ".join((text or "").split()), width), "  ")


os.environ.setdefault("MCP_LOG_LEVEL", "WARNING")
