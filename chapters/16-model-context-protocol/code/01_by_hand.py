"""An MCP server without a library, and a real MCP client that talks to it."""

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import tickets  # noqa: E402

TOOLS = [{
    "name": "read_ticket",
    "description": "Read one ticket, with its status and its team.",
    "inputSchema": {"type": "object", "required": ["number"],
                    "properties": {"number": {"type": "integer"}}}}]


def answer(method, params):
    if method == "server/discover":  # who are you, and which versions do you know?
        return {"supportedVersions": ["2026-07-28"], "capabilities": {"tools": {}},
                "ttlMs": 60_000, "cacheScope": "public"}
    if method == "tools/list":
        return {"tools": TOOLS, "ttlMs": 60_000, "cacheScope": "public"}
    if method == "tools/call" and params["name"] == "read_ticket":
        try:
            text, failed = tickets.read(params["arguments"]["number"]), False
        except LookupError as error:  # for the model, so that it can try again
            text, failed = str(error), True
        return {"content": [{"type": "text", "text": text}], "isError": failed}


def serve():
    """One line of JSON comes in on stdin, and one goes out on stdout."""
    for line in sys.stdin:
        request = json.loads(line)
        result = answer(request["method"], request.get("params", {}))
        reply = {"result": {"resultType": "complete"} | result} if result else {
            "error": {"code": -32601, "message": "Method not found"}}
        print(json.dumps({"jsonrpc": "2.0", "id": request.get("id")} | reply),
              flush=True)
        for arrow, message in (("->", request), ("<-", reply)):
            message.get("params", {}).pop("_meta", None)
            print(arrow, json.dumps(message)[:86], file=sys.stderr, flush=True)


async def main():
    from mcp import Client, StdioServerParameters, stdio_client
    server = StdioServerParameters(command=sys.executable, args=[__file__, "serve"])
    async with Client(stdio_client(server, errlog=sys.stdout)) as client:
        print("tools:", [t.name for t in (await client.list_tools()).tools])
        for number in (4711, 9999):
            result = await client.call_tool("read_ticket", {"number": number})
            print(f"{number}: error={result.is_error}, "
                  f"{result.content[0].text.splitlines()[0]}")


if __name__ == "__main__":
    serve() if sys.argv[1:] == ["serve"] else asyncio.run(main())
