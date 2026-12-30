"""An agent gets its tools from an MCP server. It can't tell them from our own."""

import asyncio
import logging
import os
import warnings
from importlib import import_module
from pathlib import Path
import sys

warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)
sys.path.insert(0, str(Path(__file__).parent))
from langchain.agents import create_agent  # noqa: E402
from langchain.chat_models import init_chat_model  # noqa: E402
from langchain_core.tools import StructuredTool  # noqa: E402
from mcp import Client  # noqa: E402

SERVER = import_module("02_server").SERVER
MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")


def model(name=MODEL):
    """LiteLLM writes ollama_chat/llama3.1:8b, and LangChain ollama:llama3.1:8b."""
    provider, name = name.split("/", 1)
    local = {"num_ctx": 8192} if provider.startswith("ollama") else {}
    return init_chat_model(name, model_provider=provider.removesuffix("_chat"),
                           temperature=0, **local)


async def tools_from(client):
    """Name, description and schema come from the server. The call goes back there."""
    def wrap(tool):
        async def call(**arguments):
            result = await client.call_tool(tool.name, arguments)
            return "\n".join(c.text for c in result.content if c.type == "text")
        return StructuredTool.from_function(
            coroutine=call, name=tool.name, description=tool.description,
            args_schema=tool.input_schema)
    return [wrap(tool) for tool in (await client.list_tools()).tools]


async def main():
    async with Client(SERVER) as client:
        agent = create_agent(model(), await tools_from(client), system_prompt=(
            "You help the people at a bike company with their tickets. "
            f"{client.instructions} After a tool has answered, tell the user the "
            "result in plain words."))
        for task in ("Which open tickets are about brakes?",
                     "What does the customer want in ticket 4712?",
                     "Give ticket 4714 to the shop team."):
            result = await agent.ainvoke({"messages": [("user", task)]},
                                         {"recursion_limit": 12})
            print(task)
            for message in result["messages"]:
                for call in getattr(message, "tool_calls", None) or []:
                    print(f"  {call['name']} {call['args']}"[:88])
            print("  ->", " ".join(result["messages"][-1].text.split())[:82])


if __name__ == "__main__":
    asyncio.run(main())
