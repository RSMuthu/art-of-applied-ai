"""What harness.yaml can't say: how to call our model, and when a file exists."""

import json
import os

import harnessweaver as hw
from pydantic import BaseModel

from guarded_agent.drive import inside


class Settings(BaseModel):
    num_ctx: int = 8192
    timeout: float = 120


@hw.provider(port="ModelProvider", name="kestrel.litellm", config=Settings,
             latency_class="slow")
class LiteLLM:
    """Every model call of this book goes through LiteLLM, and so does this one."""

    def __init__(self, config):
        os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
        import litellm
        self.config, self.call = config, litellm.acompletion

    async def generate(self, request, env):
        messages = []
        for m in request.messages:
            message = {"role": m.role.value, "content": m.content}
            if m.tool_calls:
                message["tool_calls"] = [
                    {"id": c.id, "type": "function", "function": {
                        "name": c.name, "arguments": json.dumps(c.arguments)}}
                    for c in m.tool_calls]
            if m.tool_call_id:
                message["tool_call_id"] = m.tool_call_id
            messages.append(message)
        tools = [{"type": "function", "function": {
            "name": t.name, "description": t.description, "parameters": t.input_schema}}
            for t in request.tools]
        try:
            reply = await self.call(
                model=os.getenv("COURSE_MODEL", request.model), messages=messages,
                tools=tools or None, temperature=0, max_tokens=400,
                timeout=self.config.timeout, num_ctx=self.config.num_ctx)
        except Exception as error:
            raise hw.ProviderError(type(error).__name__) from error
        message = reply.choices[0].message
        return hw.ModelResponse(
            model=reply.model, text=message.content or "",
            tool_calls=tuple(
                hw.ToolCall(id=c.id, name=c.function.name,
                            arguments=json.loads(c.function.arguments))
                for c in message.tool_calls or ()),
            usage=hw.Usage(input_tokens=reply.usage.prompt_tokens,
                           output_tokens=reply.usage.completion_tokens))


@hw.middleware(hooks=["tool.before"], fail_mode="closed", timeout="1s")
async def ask_before_overwriting(event, env):
    """A new file is fine. Writing over an old one waits for a person."""
    if (event.tool.name == "write_file" and event.approval is None
            and inside(event.call.arguments["path"]).exists()):
        return hw.Suspend(reason="this file exists already", approver_role="owner")
    return None


plugin = hw.Plugin(namespace="kestrel", version="1.0.0", providers=[LiteLLM],
                   middleware=[ask_before_overwriting])
