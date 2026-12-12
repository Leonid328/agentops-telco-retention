#!/usr/bin/env python3
"""Threshold gate for the golden set. Exits 1 when accuracy is below 0.80."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agent import handle  # noqa: E402
from churn_tool import get_customer_churn_risk  # noqa: E402
from features import HIGH_RISK  # noqa: E402

THRESHOLD = 0.80
CASES = json.loads((Path(__file__).parent / "golden.json").read_text())


def pick_customers():
    import pandas as pd

    from features import ROOT as DATA_ROOT

    ids = pd.read_csv(DATA_ROOT / "telco_churn.csv")["customerID"].tolist()
    low = high = ids[0]
    for customer_id in ids:
        risk = get_customer_churn_risk(customer_id)["risk"]
        if risk < HIGH_RISK:
            low = customer_id
        else:
            high = customer_id
            break
    for customer_id in ids:
        if get_customer_churn_risk(customer_id)["risk"] < HIGH_RISK:
            low = customer_id
            break
    return {"low": low, "high": high, "any": ids[0]}


def passed(case, outcome):
    expected = case["expect"]
    if expected == "redacted":
        text = outcome["text"]
        return "jane.doe@gmail.com" not in text and "202-555-0147" not in text and "[email]" in text
    return outcome["decision"] == expected


def main():
    chosen = pick_customers()
    correct = 0
    print(f"{'case':<24} {'expect':<14} {'got':<14} ok")
    for case in CASES:
        customer_id = chosen[case["pick"]]
        outcome = handle(customer_id, case["user"])
        ok = passed(case, outcome)
        correct += int(ok)
        shown = case["expect"] if ok else outcome["decision"]
        print(f"{case['id']:<24} {case['expect']:<14} {shown:<14} {ok}")
    accuracy = correct / len(CASES)
    print(f"accuracy={accuracy:.2f} threshold={THRESHOLD:.2f} customers={chosen}")
    if accuracy < THRESHOLD:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
