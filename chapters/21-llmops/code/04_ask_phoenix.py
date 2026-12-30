"""Questions that you can answer once the traces are in one place."""

import importlib
import os
from collections import defaultdict
from datetime import datetime
from statistics import median

from phoenix.client import Client

PROJECT = importlib.import_module("03_opentelemetry").PROJECT
SERVER = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:6006")


def ms(span):
    start, end = (datetime.fromisoformat(span[k]) for k in ("start_time", "end_time"))
    return (end - start).total_seconds() * 1000


if __name__ == "__main__":
    phoenix = Client(base_url=SERVER)
    spans = phoenix.spans.get_spans(project_identifier=PROJECT, limit=500)
    steps = defaultdict(list)
    for span in spans:
        steps[span["name"]].append(span)
    print(f"{'step':20} how many   middle   slowest")
    for name, found in sorted(steps.items(), key=lambda kv: -sum(map(ms, kv[1]))):
        times = [ms(s) for s in found]
        print(f"{name:20} {len(found):8} {median(times):5.0f} ms {max(times):6.0f} ms")
    print("\nthe tickets where the search was least sure")
    for s in sorted(steps["search"], key=lambda s: s["attributes"]["app.score"])[:3]:
        print(f"  {s['attributes']['app.score']:.2f}  {s['attributes']['app.page']}")
