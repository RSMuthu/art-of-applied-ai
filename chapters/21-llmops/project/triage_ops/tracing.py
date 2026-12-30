"""A span for each request and each call to a model, without a change in chapter 5."""

import os

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from triage.core import litellm

tracer = trace.get_tracer("triage-ops")
WORDS = os.getenv("TRACE_WORDS") == "yes"  # off, until you've decided who may read them


def start(exporter=None):
    """Sends spans to OTEL_EXPORTER_OTLP_ENDPOINT. Without it, nothing leaves."""
    if exporter or os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"):
        provider = TracerProvider(resource=Resource({
            "service.name": "triage", "openinference.project.name": "triage"}))
        provider.add_span_processor(BatchSpanProcessor(exporter or OTLPSpanExporter()))
        trace.set_tracer_provider(provider)
        return provider


def instrument(plain=litellm.completion):
    """Puts a span around each call. Ready-made packages do the same for you."""
    def completion(**call):
        with tracer.start_as_current_span(f"chat {call['model']}") as span:
            span.set_attributes({"gen_ai.operation.name": "chat",
                                 "gen_ai.request.model": call["model"],
                                 "gen_ai.request.temperature": call["temperature"]})
            reply = plain(**call)
            span.set_attributes({
                "gen_ai.usage.input_tokens": reply.usage.prompt_tokens,
                "gen_ai.usage.output_tokens": reply.usage.completion_tokens})
            if WORDS:
                span.set_attributes({
                    "app.question": call["messages"][-1]["content"],
                    "app.answer": reply.choices[0].message.content or ""})
            return reply
    litellm.completion = completion
