"""What the copilot may look up, as an MCP server for one ticket. It only reads."""

from typing import Annotated

from mcp.server import MCPServer
from mcp.types import ToolAnnotations
from pydantic import Field

READS = ToolAnnotations(read_only_hint=True)


def build(store, index, number):
    """No tool asks for a customer. We know who wrote the ticket, so nobody can
    talk the model into looking at somebody else."""
    mcp = MCPServer("Tallybook support", version="1.0", log_level="WARNING")

    @mcp.tool(annotations=READS)
    def help(words: Annotated[str, Field(max_length=200)]) -> str:
        """Our help pages. `words` is what you search for."""
        found = index.search(words, {"all"})[:2]
        return "\n\n".join(f"[{c['source']}] {c['text']}" for c in found)

    @mcp.tool(annotations=READS)
    def account() -> str:
        """The customer's plan, their users, and if they're the owner."""
        a = store.account(number)
        return "We don't know this address." if not a else (
            f"{a['name']}: plan {a['plan']}, {a['users']} users, {a['status']}. "
            f"The owner is {a['owner']}.")

    @mcp.tool(annotations=READS)
    def charges() -> str:
        """What the customer has paid, and when."""
        a = store.account(number)
        rows = store.rows("SELECT * FROM charges WHERE account = ? ORDER BY day DESC "
                          "LIMIT 6", a["id"]) if a else []
        return "\n".join(f"{r['day']}: {r['dollars']} dollars, {r['what']}"
                         for r in rows) or "Nothing."

    @mcp.tool(annotations=READS)
    def problems() -> str:
        """What's broken in our app at the moment, or was last week."""
        rows = store.rows("SELECT * FROM incidents ORDER BY day DESC LIMIT 5")
        return "\n".join(f"{r['day']}, {r['status']}: {r['what']}" for r in rows)

    return mcp
