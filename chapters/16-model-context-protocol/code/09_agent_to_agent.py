"""Our agent asks the agent of a supplier. It has a card, and the work is a task."""

import asyncio
from itertools import count

import httpx
from fastapi import FastAPI, Request

supplier, tasks, ids = FastAPI(), {}, count(1)
CARD = {
    "name": "Rimfire parts desk", "version": "1.0.0",
    "description": "Says when bicycle parts can be delivered, and reserves them.",
    "supportedInterfaces": [{"url": "https://rimfire.example/a2a",
                             "protocolBinding": "JSONRPC", "protocolVersion": "1.0"}],
    "capabilities": {}, "defaultInputModes": ["text/plain"],
    "defaultOutputModes": ["text/plain"],
    "skills": [{"id": "delivery-date", "name": "Delivery date", "tags": ["parts"],
                "description": "When can you deliver this many of this part?"}]}


@supplier.get("/.well-known/agent-card.json")
def card():
    return CARD


def status(state, text=None):
    says = {"message": {"messageId": f"m{next(ids)}", "role": "ROLE_AGENT",
                        "parts": [{"text": text}]}} if text else {}
    return {"state": f"TASK_STATE_{state}"} | says


@supplier.post("/a2a")
async def a2a(request: Request):
    body = await request.json()
    params = body["params"]
    if body["method"] == "SendMessage":
        message = params["message"]
        text = " ".join(part["text"] for part in message["parts"])
        task = tasks.setdefault(message.get("taskId") or f"task-{next(ids)}", {})
        if not task:  # what happens in here, with or without a model, is their secret
            task |= {"id": list(tasks)[-1], "contextId": f"talk-{next(ids)}"}
        if "inch" not in text:
            task["status"] = status("INPUT_REQUIRED", "Which size, 26 or 28 inch?")
        else:
            task["status"] = status("WORKING")
            asyncio.get_running_loop().call_later(0.3, finish, task)
        result = {"task": task}
    elif params["id"] in tasks:  # GetTask
        result = tasks[params["id"]]
    else:
        return {"jsonrpc": "2.0", "id": body["id"],
                "error": {"code": -32001, "message": "Task not found"}}
    return {"jsonrpc": "2.0", "id": body["id"], "result": result}


def finish(task):
    task["status"] = status("COMPLETED")
    task["artifacts"] = [{"artifactId": "offer", "parts": [
        {"text": "40 rims, 28 inch: on 14 January, 23.50 euros each."}]}]


async def main():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(supplier),
                                 base_url="https://rimfire.example") as http:
        async def call(method, **params):
            reply = await http.post("/a2a", headers={"A2A-Version": "1.0"}, json={
                "jsonrpc": "2.0", "id": next(ids), "method": method, "params": params})
            return reply.json()["result"]

        def says(text, **task):
            return {"messageId": f"m{next(ids)}", "role": "ROLE_USER",
                    "parts": [{"text": text}]} | task

        about = (await http.get("/.well-known/agent-card.json")).json()
        print(f"{about['name']}: {about['skills'][0]['description']}")
        task = (await call("SendMessage", message=says(
            "When can you deliver 40 rims?")))["task"]
        print(f"  {task['status']['state']}: "
              f"{task['status']['message']['parts'][0]['text']}")
        task = (await call("SendMessage", message=says(
            "28 inch, please.", taskId=task["id"], contextId=task["contextId"]),
            configuration={"returnImmediately": True}))["task"]
        while task["status"]["state"] == "TASK_STATE_WORKING":
            print(f"  {task['status']['state']}")
            await asyncio.sleep(0.2)
            task = await call("GetTask", id=task["id"])
        offer = task["artifacts"][0]["parts"][0]["text"]
        print(f"  {task['status']['state']}: {offer}")


if __name__ == "__main__":
    asyncio.run(main())
