"""Melt the adapter into the model, give it to Ollama, and compare it there."""

import shutil
import subprocess
import time

from small import DATA, EXAM, MODEL, core, only, score, soup

NAME, FOLDER = "llama-triage", DATA.parent / "merged"  # the licence wants "llama" first
STOP = "PARAMETER stop <|eot_id|>\nPARAMETER temperature 0\n"


def template():
    """What the model has seen around each ticket in its training, sign by sign."""
    from transformers import AutoTokenizer
    seen = AutoTokenizer.from_pretrained(FOLDER / "triage").apply_chat_template(
        only("{{ .Prompt }}"), tokenize=False, add_generation_prompt=True)
    return f'TEMPLATE """{seen}"""\n{STOP}'


def create(name, rest, bits="int8"):
    recipe = FOLDER / f"{name}.Modelfile"
    recipe.write_text(f"FROM ./triage\n{rest}")
    subprocess.run(["ollama", "create", name, "-f", recipe, "--quantize", bits],
                   cwd=FOLDER, check=True, capture_output=True)


def exam(model, chats):
    replies, tokens, start = [], 0, time.perf_counter()
    for chat in chats:
        r = core.litellm.completion(model=model, messages=chat, temperature=0,
                                    max_tokens=60, timeout=60)
        replies.append(r.choices[0].message.content)
        tokens += r.usage.prompt_tokens
    ms = (time.perf_counter() - start) * 1000 / len(chats)
    return score(replies), tokens / len(chats), ms


if __name__ == "__main__":
    shutil.rmtree(FOLDER, ignore_errors=True)
    FOLDER.mkdir()
    soup("merge", "--backend", "mlx", "--adapter", "./adapters/triage",
         "--output", "./merged/triage", "--dequantize")
    prompt, short = core.load_prompt("v1"), [only(t["text"]) for t in EXAM]
    print("in Ollama                    right    tokens in    for one ticket")
    for name, bits, chats in (
            ("8B, with chapter 5's prompt", None,
             [core.render(prompt, t["text"]) for t in EXAM]),
            ("1B, trained, with 4 bits", "int4", short),
            ("1B, trained, with 8 bits", "int8", short)):
        if bits:
            create(NAME, template(), bits)
        model = f"ollama_chat/{NAME}" if bits else MODEL
        exam(model, chats[:2])  # loads the model, and doesn't count
        right, tokens, ms = exam(model, chats)
        print(f"{name:27} {right:2} of {len(EXAM)} {tokens:9.0f} {ms:12.0f} ms")
