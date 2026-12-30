"""The ticket system as an MCP server: three tools, a resource and a prompt."""

import sys
from pathlib import Path
from typing import Literal

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

sys.path.insert(0, str(Path(__file__).parent))
import tickets  # noqa: E402

mcp = MCPServer("Kestrel tickets", version="1.0", instructions=(
    "Tickets of a bike company. Search first, then read."), log_level="WARNING")
READS = ToolAnnotations(read_only_hint=True)


@mcp.tool(annotations=READS)
def search_tickets(words: str, status: Literal["open", "waiting", "closed"] = "open"
                   ) -> list[str]:
    """Find tickets by a few words, such as "brakes" or "card twice"."""
    return tickets.search(words, status)


@mcp.tool(annotations=READS)
def read_ticket(number: int) -> str:
    """Read one ticket, with its status and its team."""
    try:
        return tickets.read(number)
    except LookupError as error:
        raise ToolError(str(error)) from error  # other errors stay on the server


@mcp.tool(annotations=ToolAnnotations(read_only_hint=False, idempotent_hint=True))
def assign_ticket(number: int, team: Literal["workshop", "shop", "accounts",
                                             "logistics"]) -> str:
    """Give a ticket to a team."""
    try:
        return tickets.assign(number, team)
    except LookupError as error:
        raise ToolError(str(error)) from error


@mcp.resource("ticket://{number}")
def ticket(number: int) -> str:
    """One ticket as text, for a person who picks it from a list."""
    return tickets.read(number)


@mcp.prompt()
def triage(number: str) -> str:
    """Sort one ticket: which team, and what's the next step?"""
    return (f"Read ticket {number}. Which team should have it: "
            f"{', '.join(tickets.TEAMS)}? Assign it, and tell me why in one sentence.")


if __name__ == "__main__":
    mcp.run()  # stdio; for the network see 04_remote.py
