"""What does a client see of our server? And what happens when it asks for nonsense?"""

import asyncio
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters

SERVER = StdioServerParameters(command=sys.executable,
                               args=[str(Path(__file__).with_name("server.py"))])


async def main():
    async with Client(SERVER) as client:
        print(f"{client.server_info.name}, protocol {client.protocol_version}")
        for tool in (await client.list_tools()).tools:
            fields = ", ".join(tool.input_schema["properties"])
            only_reads = tool.annotations.read_only_hint
            print(f"  tool      {tool.name}({fields}), only reads: {only_reads}")
        for r in (await client.list_resource_templates()).resource_templates:
            print(f"  resource  {r.uri_template}")
        for p in (await client.list_prompts()).prompts:
            print(f"  prompt    {p.name}: {p.description}")
        print()
        for name, arguments in (
                ("search_tickets", {"words": "brakes card"}),
                ("assign_ticket", {"number": 4711, "team": "logistics"}),
                ("read_ticket", {"number": 12}),
                ("assign_ticket", {"number": 4711, "team": "marketing"})):
            result = await client.call_tool(name, arguments)
            text = " / ".join(c.text for c in result.content).splitlines()
            print(f"{name} {arguments}")
            for line in text[:3]:
                print(f"  {'ERROR ' * result.is_error}{line[:78]}")


if __name__ == "__main__":
    asyncio.run(main())
