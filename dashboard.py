#!/usr/bin/env python3
"""Build a one-page cost dashboard from the saved traces."""

import json
from pathlib import Path

from features import ROOT

RUNS = ROOT / "runs"
OUT = ROOT / "proof" / "dashboard.html"


def load_runs():
    rows = []
    for path in sorted(RUNS.glob("*.json")):
        rows.append(json.loads(path.read_text()))
    return rows


def main():
    runs = load_runs()
    if not runs:
        raise SystemExit("No runs yet. Start the agent first.")
    avg = sum(item["cost_usd"] for item in runs) / len(runs)
    span_rows = []
    for item in runs:
        for recorded in item["spans"]:
            span_rows.append(
                f"<tr><td>{item['run_id']}</td><td>{recorded['name']}</td>"
                f"<td>{recorded['kind']}</td><td>{recorded['latency_ms']}</td>"
                f"<td>{recorded['cost_usd']}</td></tr>"
            )
    run_rows = "".join(
        f"<tr><td>{item['run_id']}</td><td>{item['name']}</td>"
        f"<td>{item['cost_usd']}</td><td>{item['latency_ms']}</td>"
        f"<td>{item['budget_usd']}</td><td>{'yes' if item['stopped'] else 'no'}</td></tr>"
        for item in runs
    )
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Retention agent cost</title>
<style>
  body {{ margin: 0; font-family: Georgia, serif; background: #f4efe6; color: #1c1915; }}
  main {{ max-width: 980px; margin: 0 auto; padding: 32px 20px 60px; }}
  h1 {{ font-weight: 500; font-size: 34px; margin-bottom: 4px; }}
  p {{ color: #5c564c; }}
  .stats {{ display: flex; gap: 16px; margin: 24px 0; }}
  .stat {{ background: white; border: 1px solid #e2d8c8; padding: 16px 18px; min-width: 180px; }}
  .stat b {{ display: block; font-size: 28px; margin-top: 6px; }}
  table {{ width: 100%; border-collapse: collapse; background: white; }}
  th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid #eee4d6; font-size: 14px; }}
  th {{ font-family: -apple-system, sans-serif; font-size: 12px; letter-spacing: .04em; text-transform: uppercase; }}
</style>
</head>
<body>
<main>
  <h1>Telco retention · cost</h1>
  <p>Average dollars per run, and the latency of every span in the trace.</p>
  <div class="stats">
    <div class="stat">Runs<b>{len(runs)}</b></div>
    <div class="stat">Avg $/run<b>${avg:.4f}</b></div>
    <div class="stat">Spans<b>{len(span_rows)}</b></div>
  </div>
  <h2>Runs</h2>
  <table>
    <tr><th>Run</th><th>Name</th><th>$</th><th>Latency ms</th><th>Budget</th><th>Stopped</th></tr>
    {run_rows}
  </table>
  <h2>Spans</h2>
  <table>
    <tr><th>Run</th><th>Span</th><th>Kind</th><th>Latency ms</th><th>$</th></tr>
    {''.join(span_rows)}
  </table>
</main>
</body>
</html>
"""
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(html)
    print(OUT)


if __name__ == "__main__":
    main()
