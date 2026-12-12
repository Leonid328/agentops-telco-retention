"""Local span log plus an optional export to Arize Phoenix over OTLP."""

import json
import os
import time
import uuid
from contextlib import contextmanager

from features import PRICE_PER_1K_TOKENS, ROOT

RUNS = ROOT / "runs"
RUNS.mkdir(exist_ok=True)


class BudgetExceeded(RuntimeError):
    pass


class Run:
    def __init__(self, name, budget_usd):
        self.id = uuid.uuid4().hex[:12]
        self.name = name
        self.budget_usd = budget_usd
        self.cost_usd = 0.0
        self.spans = []
        self.started = time.perf_counter()
        self.stopped = False
        self.stop_reason = ""
        self._root = None
        self._token = None
        self._open_root()

    def finish(self):
        payload = {
            "run_id": self.id,
            "name": self.name,
            "budget_usd": self.budget_usd,
            "cost_usd": round(self.cost_usd, 6),
            "latency_ms": round((time.perf_counter() - self.started) * 1000, 2),
            "stopped": self.stopped,
            "stop_reason": self.stop_reason,
            "spans": self.spans,
        }
        (RUNS / f"{self.id}.json").write_text(json.dumps(payload, indent=2))
        self._close_root()
        return payload

    def _open_root(self):
        tracer = _tracer()
        if tracer is None:
            return
        from opentelemetry import context, trace

        self._root = tracer.start_span(f"retention.{self.name}")
        self._root.set_attribute("openinference.span.kind", "CHAIN")
        self._root.set_attribute("run.id", self.id)
        self._root.set_attribute("budget.usd", self.budget_usd)
        self._token = context.attach(trace.set_span_in_context(self._root))

    def _close_root(self):
        if self._root is None:
            return
        from opentelemetry import context

        self._root.set_attribute("llm.cost.usd", round(self.cost_usd, 6))
        self._root.set_attribute("stopped", self.stopped)
        self._root.end()
        if self._token is not None:
            context.detach(self._token)
            self._token = None
        self._root = None
        provider = getattr(_tracer, "provider", None)
        if provider is not None:
            provider.force_flush()


def _tracer():
    endpoint = os.environ.get("PHOENIX_COLLECTOR_ENDPOINT", "").rstrip("/")
    if not endpoint:
        return None
    try:
        from opentelemetry import trace
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    except ImportError:
        return None
    provider = getattr(_tracer, "provider", None)
    if provider is None:
        project = os.environ.get("PHOENIX_PROJECT_NAME", "telco-retention")
        provider = TracerProvider(resource=Resource.create({"service.name": project}))
        provider.add_span_processor(
            SimpleSpanProcessor(
                OTLPSpanExporter(
                    endpoint=f"{endpoint}/v1/traces",
                    headers={"phoenix-project-name": project},
                )
            )
        )
        trace.set_tracer_provider(provider)
        _tracer.provider = provider
    return trace.get_tracer("telco-retention")


def _export_phoenix(run_id, span):
    tracer = _tracer()
    if tracer is None:
        return
    with tracer.start_as_current_span(span["name"]) as current:
        current.set_attribute("openinference.span.kind", span["kind"])
        current.set_attribute("run.id", run_id)
        current.set_attribute("llm.token_count.prompt", span["tokens_in"])
        current.set_attribute("llm.token_count.completion", span["tokens_out"])
        current.set_attribute("llm.token_count.total", span["tokens_in"] + span["tokens_out"])
        current.set_attribute("llm.cost.usd", span["cost_usd"])
        current.set_attribute("latency.ms", span["latency_ms"])


@contextmanager
def span(run, name, kind, tokens_in=0, tokens_out=0):
    started = time.perf_counter()
    cost = (tokens_in + tokens_out) / 1000 * PRICE_PER_1K_TOKENS
    run.cost_usd += cost
    record = {
        "name": name,
        "kind": kind,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "cost_usd": round(cost, 6),
        "latency_ms": 0.0,
    }
    try:
        yield record
    finally:
        record["latency_ms"] = round((time.perf_counter() - started) * 1000, 2)
        run.spans.append(record)
        _export_phoenix(run.id, record)
        if run.cost_usd > run.budget_usd:
            run.stopped = True
            run.stop_reason = "budget"
            from sla import breaker

            breaker.open(run)
            raise BudgetExceeded(
                f"cost ${run.cost_usd:.4f} exceeded budget ${run.budget_usd:.2f}"
            )
