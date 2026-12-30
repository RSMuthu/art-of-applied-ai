"""The same trace with OpenTelemetry, so that any tool can read it."""

import os

import desk
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter

PROJECT = "tallybook-helpdesk"
tracer = trace.get_tracer("helpdesk")


def start(exporter):
    """Once, when the program starts. The exporter decides where the spans go."""
    provider = TracerProvider(resource=Resource({
        "service.name": "helpdesk", "openinference.project.name": PROJECT}))
    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)
    return provider


def chat(messages, model=desk.MODEL):
    """One call to a model. The names of the facts come from a public list."""
    with tracer.start_as_current_span(f"chat {model.split('/')[-1]}") as span:
        reply = desk.write(messages, model)
        span.set_attributes({
            "gen_ai.operation.name": "chat",
            "gen_ai.request.model": model,
            "gen_ai.request.temperature": 0,
            "gen_ai.usage.input_tokens": reply.usage.prompt_tokens,
            "gen_ai.usage.output_tokens": reply.usage.completion_tokens,
            "gen_ai.response.finish_reasons": [reply.choices[0].finish_reason]})
        return reply.choices[0].message.content


def handle(ticket, customer):
    with tracer.start_as_current_span("ticket") as span:
        span.set_attribute("app.customer", customer)
        with tracer.start_as_current_span("search") as found:
            page, score = desk.search(ticket)
            found.set_attributes({"app.page": page, "app.score": score})
        return chat(desk.question(ticket, page))


def short(span):
    facts = "".join(f"\n    {k}: {v}" for k, v in span.attributes.items())
    ms = (span.end_time - span.start_time) // 1_000_000
    where = f"inside {span.parent.span_id:x}" if span.parent else "the whole request"
    return f"{span.name}, {ms} ms, {span.context.span_id:x}, {where}{facts}\n"


if __name__ == "__main__":
    server = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT")  # http://localhost:6006
    provider = start(OTLPSpanExporter() if server else ConsoleSpanExporter(
        formatter=short))
    for ticket in desk.TICKETS[:12 if server else 1]:
        handle(ticket["text"], "harbour-bakery")
    provider.shutdown()  # sends what's still waiting
