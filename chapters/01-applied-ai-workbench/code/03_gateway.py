"""One call, two providers: print the request LiteLLM would send to each. No network."""

import json
import os

# Use the price list and header list bundled with LiteLLM instead of downloading them.
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
os.environ.setdefault("LITELLM_LOCAL_ANTHROPIC_BETA_HEADERS", "True")
os.environ.setdefault("ANTHROPIC_API_KEY", "not-a-real-key")  # nothing is sent
import litellm  # noqa: E402
from litellm.types.utils import CallTypes  # noqa: E402
from litellm.utils import return_raw_request  # noqa: E402

litellm.suppress_debug_info = True
CALL = dict(
    messages=[
        {"role": "system", "content": "You answer in one sentence."},
        {"role": "user", "content": "What is an invoice?"},
    ],
    max_tokens=80,
    temperature=0,
    num_ctx=8192,  # an Ollama setting: watch where it ends up
    drop_params=True,  # drop standard settings the model doesn't accept
)

for model in ("ollama_chat/llama3.1:8b", "anthropic/claude-haiku-5-5"):
    request = return_raw_request(
        endpoint=CallTypes.completion, kwargs=CALL | {"model": model}
    )
    print(f"# {model}\nPOST {request['raw_request_api_base']}")
    print(json.dumps(request["raw_request_body"], indent=2), "\n")
