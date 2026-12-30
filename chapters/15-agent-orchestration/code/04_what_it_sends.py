"""What does a deep agent put into the first prompt, before you've said a word?"""

import json
import os
import sys
from pathlib import Path

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
from langchain.agents.middleware import TodoListMiddleware
from langchain_core.language_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langchain_core.utils.function_calling import convert_to_openai_tool
from litellm import token_counter

sys.path.insert(0, str(Path(__file__).parent))
from deepagents import create_deep_agent  # noqa: E402
from trip import MODEL  # noqa: E402

seen = {}


class Listener(GenericFakeChatModel):
    """It writes down what it gets, and says that it's done. No real model runs."""

    def bind_tools(self, tools, **_):
        seen["tools"] = [convert_to_openai_tool(tool) for tool in tools]
        return self

    def _generate(self, messages, *args, **more):
        seen["system"] = messages[0].text
        return super()._generate(messages, *args, **more)


def first_prompt(**options):
    listener = Listener(messages=iter([AIMessage("Done.")]))
    create_deep_agent(listener, **options).invoke({"messages": [("user", "Hello")]})
    return seen["system"], seen["tools"]


def count(text):
    return token_counter(MODEL, text=text)


if __name__ == "__main__":
    for name, middleware in (("the default", []),
                             ("with a todo list", [TodoListMiddleware()])):
        system, tools = first_prompt(middleware=middleware)
        print(f"{name}: {count(system):,} tokens of instructions, "
              f"{count(json.dumps(tools)):,} for {len(tools)} tools")
        for tool in tools:
            if middleware and tool["function"]["name"] != "write_todos":
                continue  # the others are the same as above
            print(f"  {tool['function']['name']:12} {count(json.dumps(tool)):5,}  "
                  f"{tool['function']['description'].split('.')[0].strip()[:62]}")
