"""The same job for the model behind three sets of tools. Which one does it get right?"""

import json
import os
import sys
from importlib import import_module
from pathlib import Path

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
loop = import_module("05_tool_loop")

# The amount alone gives the wrong verdict every time. Only the converted one is right.
EXPENSES = [("A team lunch", 58, "GBP", "meals"), ("A taxi", 480, "GBP", "travel"),
            ("Printer paper", 105, "USD", "office"), ("Pens", 90, "GBP", "office"),
            ("A Figma plan", 190, "GBP", "software"), ("Flowers", 48, "GBP", "other"),
            ("A client dinner", 64, "USD", "meals"), ("A flight", 530, "USD", "travel"),
            ("GitHub", 215, "USD", "software"), ("A parking fine", 54, "USD", "other")]


def check_expense(amount, currency, category):
    """Both steps in one tool, so there's no order to get wrong."""
    converted = loop.convert_to_eur(amount, currency)
    return {**converted, **loop.check_policy(category, converted["eur"])}


def execute(request):
    """One tool for everything, with a small language of its own."""
    r = json.loads(request) if isinstance(request, str) else request
    if r["action"] == "convert":
        return loop.convert_to_eur(**r["params"])
    return loop.check_policy(**r["params"])


number, text = {"type": "number"}, {"type": "string"}
currency = {"type": "string", "enum": list(loop.TO_EUR)}
category = {"type": "string", "enum": list(loop.LIMITS)}
DESIGNS = {
    "one tool for everything": ({"execute": execute}, [loop.describe(
        "execute", 'Run a request. JSON with action ("convert" with params amount and '
        'currency, or "policy" with params category and eur).', request=text)]),
    "two steps, two tools": (loop.TOOLS, loop.SCHEMAS),
    "one tool for the job": ({"check_expense": check_expense}, [loop.describe(
        "check_expense", "Check an expense in any currency against the company limit.",
        amount=number, currency=currency, category=category)]),
}


def last_verdict(question, tools, schemas, max_steps=4):
    """Run the loop and return the last policy verdict that the tools gave."""
    messages, verdict, calls = [{"role": "user", "content": question}], None, 0
    for _ in range(max_steps):
        message = litellm.completion(
            model=loop.MODEL, messages=messages, tools=schemas, temperature=0,
            max_tokens=200, timeout=120).choices[0].message
        if not message.tool_calls:
            break
        messages.append(message.model_dump(exclude_none=True))
        for call in message.tool_calls:
            result, calls = loop.run(call, tools), calls + 1
            verdict = result.get("allowed", verdict)
            messages.append({"role": "tool", "tool_call_id": call.id,
                             "name": call.function.name, "content": json.dumps(result)})
    return verdict, calls


if __name__ == "__main__":
    print("tools                      right   wrong   no verdict   calls")
    for name, (tools, schemas) in DESIGNS.items():
        right = wrong = calls = 0
        for what, amount, money, kind in EXPENSES:
            question = (f"{what} cost {amount} {money}. Convert it to euros, then check "
                        f"it against the policy for {kind}. Is it allowed?")
            got, n = last_verdict(question, tools, schemas)
            truth = check_expense(amount, money, kind)["allowed"]
            right += got == truth
            wrong += got == (not truth)
            calls += n
        none = len(EXPENSES) - right - wrong
        print(f"{name:25} {right:6} {wrong:7} {none:12} {calls:7}", flush=True)
