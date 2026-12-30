"""The trace is the first thing you open when something breaks. Who else opens it?"""

import json
import re

STEPS = [
    ("read_file", {"path": ".env"}, "SHOP_API_KEY=kes-live-51f0c2a9d77e4b"),
    ("call_shop", {"url": "https://shop.example/orders",
                   "headers": {"Authorization": "Bearer kes-live-51f0c2a9d77e4b"}},
     "200, 14 orders"),
    ("write_file", {"path": "notes/lena.txt",
                    "text": "Call lena.vogt@example.com about the 4400 euros"}, "ok"),
]
SECRET = re.compile(r"\b(?:kes|sk|ghp)[-_][\w-]{12,}")
MAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
HIDE = {"authorization", "password", "token", "api_key", "text"}  # by name, always


def clean(value, key=""):
    """Walk through the whole thing. A key can sit at any depth."""
    if key.lower() in HIDE:
        return f"[{len(str(value))} characters]"
    if isinstance(value, dict):
        return {k: clean(v, k) for k, v in value.items()}
    if isinstance(value, list):
        return [clean(v) for v in value]
    if isinstance(value, str):
        return MAIL.sub("[mail]", SECRET.sub("[secret]", value))
    return value


def line(name, arguments, result):
    return json.dumps({"tool": name, "arguments": arguments, "result": result})


if __name__ == "__main__":
    for title, wash in (("as it was", lambda x: x), ("cleaned", clean)):
        lines = [line(n, wash(a), wash(r)) for n, a, r in STEPS]
        print(f"{title}: the key is in {sum('kes-live' in x for x in lines)} of "
              f"{len(lines)} lines")
        for text in lines:
            print("  " + text)
