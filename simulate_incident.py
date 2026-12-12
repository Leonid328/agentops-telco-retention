#!/usr/bin/env python3
"""The failure from the post-mortem, with the SLA stop switched on.

Without a step limit the agent would keep calling the tool with a made-up
customer id. The hard stop at $0.15 opens the circuit breaker instead.
"""

from churn_tool import get_customer_churn_risk
from features import BASE_HARD_STOP_USD
from sla import breaker
from tracing import BudgetExceeded, Run, span


def run_loop():
    breaker.state = "CLOSED"
    run = Run(name="incident-loop", budget_usd=BASE_HARD_STOP_USD)
    calls = 0
    try:
        while calls < 20:
            calls += 1
            with span(run, "tool.get_customer_churn_risk", "TOOL", tokens_in=1200, tokens_out=800):
                try:
                    get_customer_churn_risk("UNKNOWN")
                except KeyError:
                    # The broken agent treated a soft failure as "try again".
                    continue
    except BudgetExceeded:
        pass
    trace = run.finish()
    return {
        "calls_attempted": calls,
        "cost_usd": trace["cost_usd"],
        "breaker": breaker.state,
        "stopped": trace["stopped"],
    }


if __name__ == "__main__":
    print(run_loop())
