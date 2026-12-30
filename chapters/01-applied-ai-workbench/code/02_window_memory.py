"""Load the same model with four context windows and see how much memory each takes."""

import os

import httpx

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b").split("/", 1)[-1]
server = httpx.Client(
    base_url=os.getenv("OLLAMA_API_BASE", "http://localhost:11434"), timeout=180
)


def find(path):
    models = server.get(path).json()["models"]
    return next(m for m in models if m["name"].startswith(MODEL))


card = server.post("/api/show", json={"model": MODEL}).json()
on_disk = find("/api/tags")
details = card["details"]
print(f"{MODEL}: {details['parameter_size']} parameters, "
      f"{details['quantization_level']}, {on_disk['size'] / 1e9:.1f} GB on disk")
longest = card["model_info"]["llama.context_length"]
print(f"longest window it was trained for: {longest:,} tokens\n")

print(f"{'asked for':>9}  {'got':>7}  in memory")
for window in (2048, 8192, 32768, None):  # None: let Ollama choose
    # A request with no messages loads the model and generates nothing.
    options = {"num_ctx": window} if window else {}
    server.post("/api/chat", json={"model": MODEL, "options": options})
    loaded = find("/api/ps")
    print(f"{window or 'nothing':>9}  {loaded['context_length']:>7,}  "
          f"{loaded['size'] / 1e9:.1f} GB")
