"""Look inside a local model: its tokens, its two speeds, its dice and its memory."""

import argparse
import os
import sys
from collections import Counter

import httpx

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b").split("/", 1)[-1]
OLLAMA = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
SENTENCES = {
    "English": "Your invoice is overdue. Please pay it by Friday.",
    "German": "Ihre Rechnung ist überfällig. Bitte bezahlen Sie sie bis Freitag.",
    "Hindi": "आपका चालान बकाया है। कृपया शुक्रवार तक इसका भुगतान करें।",
}


def post(path, **body):
    body["model"] = MODEL
    reply = httpx.post(f"{OLLAMA}/api/{path}", json=body, timeout=600)
    reply.raise_for_status()
    return reply.json()


def generate(prompt, raw=False, **options):
    options = {"num_ctx": 8192, "temperature": 0} | options
    return post("generate", prompt=prompt, raw=raw, stream=False, options=options)


def speeds(reply):
    """Tokens per second for reading and for writing, and the wait before word one."""
    fresh = reply["prompt_eval_count"] - reply.get("prompt_eval_cached_count", 0)
    read, wrote = reply["prompt_eval_duration"] / 1e9, reply["eval_duration"] / 1e9
    return fresh / read, reply["eval_count"] / wrote, read


def memory_gb(parameters, bits, tokens, layers, kv_heads, head_size, kv_bytes=2):
    weights = parameters * bits / 8
    cache = 2 * tokens * layers * kv_heads * head_size * kv_bytes  # a key and a value
    return weights / 1e9, cache / 1e9


def shape(info):
    """Layers, key/value heads and head size, from Ollama's description of a model."""
    kind = info["general.architecture"]
    heads = info[f"{kind}.attention.head_count"]
    return {
        "layers": info[f"{kind}.block_count"],
        "kv_heads": info.get(f"{kind}.attention.head_count_kv", heads),
        "head_size": info.get(f"{kind}.attention.key_length",
                              info[f"{kind}.embedding_length"] // heads),
    }


def tokens(args):
    texts = {f"text {i}": t for i, t in enumerate(args.text, 1)} or SENTENCES
    marker = generate("a", raw=True, num_predict=1)["prompt_eval_count"] - 1
    for name, text in texts.items():
        n = generate(text, raw=True, num_predict=1)["prompt_eval_count"] - marker
        print(f"{name:10} {len(text):5} characters  {n:5} tokens")


def speed(args):
    generate("Hello", num_predict=1)  # load the model first
    line = "Invoice {n}: client {n}, amount {n}00 dollars, paid on time.\n"
    table = "".join(line.format(n=n) for n in range(100, 100 + args.lines))
    for name, question in (("first question", "Summarize this list."),
                           ("second question", "Which client paid the most?")):
        reply = generate(f"{table}\n{question}", num_predict=60)
        read, write, wait = speeds(reply)
        print(f"{name:16} {reply['prompt_eval_count']:6,} tokens in, "
              f"{reply.get('prompt_eval_cached_count', 0):6,} cached, "
              f"{wait:5.2f} s to read, writes {write:3.0f} tokens per second")


def sampling(args):
    for temperature in (0, 0.7, 1.5):
        replies = Counter(
            generate(args.prompt, temperature=temperature, seed=i, num_predict=8)
            ["response"].strip() for i in range(args.times))
        best, count = replies.most_common(1)[0]
        print(f"temperature {temperature:3}: {len(replies):2} different answers in "
              f"{args.times}, most often {best!r} ({count}x)")


def memory(args):
    info = post("show")["model_info"]
    size = args.parameters * 1e9 if args.parameters else info["general.parameter_count"]
    window = info[info["general.architecture"] + ".context_length"]
    print(f"{size / 1e9:.1f} billion parameters, "
          f"window up to {window:,} tokens")
    print("  bits   weights   cache at " + "   ".join(f"{t:>7,}" for t in args.context))
    for bits in (16, 8.5, 4.9):
        pairs = [memory_gb(size, bits, t, **shape(info)) for t in args.context]
        print(f"  {bits:4}  {pairs[0][0]:5.1f} GB            "
              + "   ".join(f"{cache:4.1f} GB" for _, cache in pairs))


def main():
    ap = argparse.ArgumentParser(prog="llm_xray", description=__doc__)
    sub = ap.add_subparsers(required=True)
    p = sub.add_parser("tokens", help="count tokens; without text, compare languages")
    p.add_argument("text", nargs="*")
    p.set_defaults(run=tokens)
    p = sub.add_parser("speed", help="time reading and writing")
    p.add_argument("--lines", type=int, default=100)
    p.set_defaults(run=speed)
    p = sub.add_parser("sampling", help="ask the same thing many times")
    p.add_argument("prompt", nargs="?",
                   default="Suggest a name for an invoicing app. Reply with the name.")
    p.add_argument("--times", type=int, default=20)
    p.set_defaults(run=sampling)
    p = sub.add_parser("memory", help="weights and cache at several sizes")
    p.add_argument("--parameters", type=float, help="in billions (default: this model)")
    p.add_argument("--context", type=int, nargs="+", default=[4096, 32768, 131072])
    p.set_defaults(run=memory)
    args = ap.parse_args()
    try:
        args.run(args)
    except httpx.HTTPError as e:
        sys.exit(f"Ollama at {OLLAMA} didn't answer for {MODEL}: {e}")


if __name__ == "__main__":
    main()
