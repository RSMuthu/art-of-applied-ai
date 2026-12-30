"""The same weights with another template. What does the model see now?"""

import importlib

from small import EXAM, core, only, score

ollama = importlib.import_module("08_into_ollama")
FROM_MEMORY = """TEMPLATE \"\"\"<|start_header_id|>user<|end_header_id|>

{{ .Prompt }}<|eot_id|><|start_header_id|>assistant<|end_header_id|>

\"\"\"
"""
CHATML = """TEMPLATE \"\"\"<|im_start|>user
{{ .Prompt }}<|im_end|>
<|im_start|>assistant
\"\"\"
"""


def templates():
    return {"the one from the training": ollama.template(),
            "Llama's, written from memory": FROM_MEMORY + ollama.STOP,
            "another model's (ChatML)": CHATML + ollama.STOP,
            "none, only the text": 'TEMPLATE "{{ .Prompt }}"\n' + ollama.STOP}


if __name__ == "__main__":
    print(ollama.template(), "\n")
    for name, rest in templates().items():
        ollama.create("llama-triage-test", rest)
        said = [core.litellm.completion(
            model="ollama_chat/llama-triage-test", messages=only(t["text"]),
            max_tokens=30, timeout=60) for t in EXAM]
        replies = [r.choices[0].message.content for r in said]
        tokens = sum(r.usage.prompt_tokens for r in said) / len(said)
        print(f"{name}: {score(replies)} of {len(EXAM)}, {tokens:.0f} tokens in")
        for reply in replies[:2]:
            print("  ", " ".join(reply.split())[:78])
    ollama.subprocess.run(["ollama", "rm", "llama-triage-test"], capture_output=True)
