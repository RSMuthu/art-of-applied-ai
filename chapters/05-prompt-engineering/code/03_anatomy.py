"""A one-line prompt against the six-part prompt, on four tickets; read the replies."""

from evalkit import STRUCTURED, ask, load, messages, parse

NAIVE = "Classify this support ticket by category and urgency."

for t in load()[:4]:
    print(f"--- {t['id']}  want {t['category']}/{t['urgency']}")
    print(t["text"])
    for name, system in [("naive", NAIVE), ("structured", STRUCTURED)]:
        reply, usage, secs = ask(messages(system, t["text"]))
        print(
            f"\n[{name}] {usage.prompt_tokens} tokens in, {secs:.1f}s, "
            f"parsed: {parse(reply)}"
        )
        print(reply.strip()[:400])
    print()
