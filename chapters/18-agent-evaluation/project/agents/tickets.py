"""An agent with the ticket server of chapter 16. The harness starts it for each run."""

import asyncio
import json
import logging
import os
import sys
from pathlib import Path

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402
from mcp import Client  # noqa: E402

CHAPTERS = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(CHAPTERS / "16-model-context-protocol" / "project"))
from ticket_mcp.server import build  # noqa: E402
from ticket_mcp.store import Store  # noqa: E402

logging.disable(logging.WARNING)
MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")


async def main(request, rounds=8):
    steps, tokens = [], 0
    local = {"num_ctx": 8192} if MODEL.startswith("ollama") else {}
    async with Client(build(Store(os.environ["EVAL_DB"]))) as client:
        offered = (await client.list_tools()).tools
        tools = [{"type": "function", "function": {
            "name": tool.name, "description": tool.description,
            "parameters": tool.input_schema}} for tool in offered]
        messages = [
            {"role": "system", "content": "You help the people at a bike company with "
             f"their tickets. {client.instructions} When you're done, say in one or "
             "two sentences what you did or found."},
            {"role": "user", "content": request}]
        for _ in range(rounds):
            reply = await litellm.acompletion(
                model=MODEL, messages=messages, tools=tools, temperature=0.7,
                max_tokens=400, timeout=300, **local)
            message = reply.choices[0].message
            tokens += reply.usage.total_tokens
            messages.append(message.model_dump())
            if not message.tool_calls:
                return {"answer": message.content or "", "steps": steps,
                        "tokens": tokens}
            for call in message.tool_calls:
                try:
                    arguments = json.loads(call.function.arguments)
                    result = await client.call_tool(call.function.name, arguments)
                    text = "\n".join(c.text for c in result.content if c.type == "text")
                    text = f"Error: {text}" if result.is_error else text
                except Exception as error:  # noqa: BLE001 the model gets to see it
                    arguments, text = call.function.arguments, f"Error: {error}"
                steps.append([call.function.name, arguments, text])
                messages.append({"role": "tool", "tool_call_id": call.id,
                                 "content": text})
    return {"answer": "", "steps": steps, "tokens": tokens}


print(json.dumps(asyncio.run(main(sys.argv[1]))))
