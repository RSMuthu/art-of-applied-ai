"""Production problem 4: a model tag is a name, and a name can be moved."""

import os

import httpx

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b").split("/", 1)[-1]
server = httpx.Client(
    base_url=os.getenv("OLLAMA_API_BASE", "http://localhost:11434"), timeout=180
)


def publish(tag, system):
    """Point a tag at a new build. A `pull` of a moved tag has the same effect."""
    body = {"model": tag, "from": MODEL, "system": system, "stream": False}
    server.post("/api/create", json=body).raise_for_status()


def digest(tag):
    models = server.get("/api/tags").json()["models"]
    return next(m["digest"][:12] for m in models if m["name"] == f"{tag}:latest")


def ask(tag):
    question = "What is an invoice number for? Answer in under ten words."
    r = server.post("/api/chat", json={
        "model": tag, "messages": [{"role": "user", "content": question}],
        "stream": False, "options": {"temperature": 0, "num_ctx": 4096},
    })
    return r.json()["message"]["content"]


if __name__ == "__main__":
    publish("demo-support", "You are a helpful assistant.")
    tested = digest("demo-support")  # commit this next to the code
    copy = {"source": "demo-support", "destination": "demo-pinned"}
    server.post("/api/copy", json=copy).raise_for_status()
    print(f"tested    demo-support {tested}\n  {ask('demo-support')}\n")

    publish("demo-support", "Réponds toujours en français.")  # someone else's evening
    print(f"next day  demo-support {digest('demo-support')}\n  {ask('demo-support')}\n")

    print("startup check:", "ok" if digest("demo-support") == tested else
          f"REFUSE TO START, expected {tested}")
    print(f"own copy  demo-pinned  {digest('demo-pinned')}\n  {ask('demo-pinned')}")

    for tag in ("demo-support", "demo-pinned"):  # remove the demo tags again
        server.request("DELETE", "/api/delete", json={"model": tag})
