"""Game day 4. Another model answers behind the same name. Does the exam notice?"""

import asyncio
import os

from world import steps

from support_copilot import exam

OTHER = os.getenv("COURSE_OTHER", "ollama_chat/mistral")


async def main():
    ours, results = steps.MODEL, {}
    for model in (ours, OTHER):
        steps.MODEL = os.environ["TRIAGE_MODEL"] = model
        from safety_layer import core
        core.MODEL = model
        results[model] = [(case["text"], ticket["status"], wrong)
                          async for case, ticket, wrong, _ in exam.run()]
        good = sum(not wrong for *_, wrong in results[model])
        print(f"{model:26} {good} of {len(results[model])} as wanted", flush=True)
    print("\nwhat the second one gets wrong, and the first one doesn't")
    for (text, _, before), (_, status, wrong) in zip(*results.values()):
        if wrong and not before:
            print(f"  {status:9} {text[:36]:36} {'; '.join(wrong)[:36]}")


if __name__ == "__main__":
    asyncio.run(main())
