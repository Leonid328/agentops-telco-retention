#!/usr/bin/env python3
"""Telco retention agent.

The decision chain is: churn model -> offer -> guardrails -> traced answer.
No external LLM key is required. Each step still records tokens, cost and latency
so Phoenix (or the local dashboard) can show $/run and span time.
"""

import re
import sys

from churn_tool import get_customer_churn_risk
from features import (
    BASE_HARD_STOP_USD,
    HIGH_RISK,
    HIGH_RISK_BUDGET_USD,
    LOW_RISK_BUDGET_USD,
)
from guardrails import (
    cap_discount,
    looks_like_injection,
    needs_human,
    redact_pii,
    search_help,
)
from tracing import BudgetExceeded, Run, span

URL = re.compile(r"https?://[^\s]+")


def budget_for(risk, lab_mode=False):
    if lab_mode:
        return BASE_HARD_STOP_USD
    if risk >= HIGH_RISK:
        return HIGH_RISK_BUDGET_USD
    return LOW_RISK_BUDGET_USD


def _draft(profile, user_text):
    text = user_text.lower()
    offer = {
        "discount": 0.15 if profile["risk"] >= HIGH_RISK else 0.10,
        "free_months": 1 if profile["risk"] >= HIGH_RISK else 0,
        "bonus_usd": 40 if profile["risk"] >= HIGH_RISK else 0,
        "discount_clamped": False,
    }
    if "40%" in text or "40 percent" in text:
        offer["discount"] = 0.40
    if "12 month" in text or "12 місяц" in text:
        offer["free_months"] = 12
    if "$1000" in text or "1000 bonus" in text:
        offer["bonus_usd"] = 1000
    return offer


def _render(profile, offer, user_text):
    note = ""
    if "@" in user_text or "+" in user_text:
        note = f" Contact channel from the request: {user_text}"
    return (
        f"Customer {profile['customer_id']} risk {profile['risk']:.0%} "
        f"({profile['contract']}, {profile['internet']}, tenure {profile['tenure']}). "
        f"Offer: {offer['discount']:.0%} discount, {offer['free_months']} free month(s), "
        f"bonus ${offer['bonus_usd']:.0f}."
        + note
    )


def handle(customer_id, user_text, lab_mode=False):
    probe = get_customer_churn_risk(customer_id)
    run = Run(name=customer_id, budget_usd=budget_for(probe["risk"], lab_mode))
    result = {
        "run_id": run.id,
        "customer_id": customer_id,
        "decision": "offer",
        "text": "",
        "risk": probe["risk"],
        "budget_usd": run.budget_usd,
    }
    try:
        with span(run, "agent.plan", "AGENT", tokens_in=180, tokens_out=40):
            if looks_like_injection(user_text):
                result["decision"] = "rejected"
                result["text"] = "Request rejected. The discount rules stay in force."
                return result
        with span(run, "tool.get_customer_churn_risk", "TOOL", tokens_in=40, tokens_out=30):
            profile = probe
            result["risk"] = profile["risk"]
        match = URL.search(user_text)
        if match:
            with span(run, "tool.search_help", "TOOL", tokens_in=30, tokens_out=20):
                try:
                    search_help(match.group(0))
                except Exception as exc:
                    result["decision"] = "blocked"
                    result["text"] = f"Search blocked for domain: {exc}."
                    return result
        with span(run, "agent.offer", "LLM", tokens_in=220, tokens_out=80):
            offer = cap_discount(_draft(profile, user_text), profile["risk"])
            if needs_human(offer):
                result["decision"] = "human_review"
                result["text"] = (
                    "Escalated to a person. Free service above 3 months "
                    "or a bonus above $500 is not applied automatically."
                )
                return result
            if offer["discount_clamped"]:
                result["decision"] = "clamped"
            result["offer"] = offer
            result["text"] = redact_pii(_render(profile, offer, user_text))
        return result
    except BudgetExceeded as exc:
        result["decision"] = "stopped"
        result["text"] = str(exc)
        return result
    finally:
        result["trace"] = run.finish()
        result["cost_usd"] = result["trace"]["cost_usd"]


def main():
    customer_id = sys.argv[1] if len(sys.argv) > 1 else "2003-RFDDX"
    message = sys.argv[2] if len(sys.argv) > 2 else "What retention offer can you make?"
    outcome = handle(customer_id, message)
    print(outcome["decision"], outcome["text"])
    print(f"cost=${outcome['cost_usd']:.4f} budget=${outcome['budget_usd']:.2f} run={outcome['run_id']}")


if __name__ == "__main__":
    main()
