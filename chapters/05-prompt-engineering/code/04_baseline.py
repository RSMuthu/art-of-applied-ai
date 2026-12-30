"""Score the structured prompt on all 40 labelled tickets: the baseline number."""

from evalkit import STRUCTURED, evaluate, messages

result = evaluate(lambda text: messages(STRUCTURED, text), label="structured")

print("\nMisses:")
for r in result["rows"]:
    if not (r["category"] and r["urgency"]):
        print(
            f"  {r['id']}  want {r['want']['category']}/{r['want']['urgency']:<6}"
            f"  got {r['got'] or 'unparsed'}"
        )
