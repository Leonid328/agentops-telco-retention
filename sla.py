"""Hard budget stop and a circuit breaker that notifies Slack."""

import json
import os
import urllib.request

from features import ROOT

ALERTS = ROOT / "alerts"
ALERTS.mkdir(exist_ok=True)


class CircuitBreaker:
    def __init__(self):
        self.state = "CLOSED"

    def open(self, run):
        if self.state == "OPEN":
            return
        self.state = "OPEN"
        payload = {
            "text": (
                f"Circuit breaker OPEN. Run {run.id} ({run.name}) "
                f"cost ${run.cost_usd:.4f} budget ${run.budget_usd:.2f}."
            )
        }
        (ALERTS / "circuit_open.jsonl").open("a").write(json.dumps(payload) + "\n")
        webhook = os.environ.get("SLACK_WEBHOOK_URL", "")
        if not webhook:
            return
        request = urllib.request.Request(
            webhook,
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
        )
        urllib.request.urlopen(request, timeout=5).read()


breaker = CircuitBreaker()
