"""The same exam for a large and a small model, before anybody trains anything."""

from mlx_lm import load
from small import EXAM, MODEL, SMALL, ask_all, core, only, score

V1 = core.load_prompt("v1")


def large(chats):
    texts, tokens = [], 0
    for chat in chats:
        reply = core.litellm.completion(
            model=MODEL, messages=chat, temperature=0, max_tokens=60, timeout=60)
        texts.append(reply.choices[0].message.content)
        tokens += reply.usage.prompt_tokens
    return texts, tokens


if __name__ == "__main__":
    small = load(SMALL)
    print("model     prompt       right    tokens in, for each ticket")
    for name, ask in (("8B", large), ("1B", lambda c: ask_all(*small, c, 60))):
        for prompt, chats in (
                ("chapter 5's", [core.render(V1, t["text"]) for t in EXAM]),
                ("none", [only(t["text"]) for t in EXAM])):
            replies, tokens = ask(chats)
            print(f"{name:9} {prompt:12} {score(replies):2} of {len(EXAM)} "
                  f"{tokens / len(EXAM):8.0f}", flush=True)
    print(f"\nthe small one, without a prompt, about {EXAM[14]['id']}:\n{replies[14]}")
