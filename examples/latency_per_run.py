"""Perceived latency of every run of one campaign day: median and 95th percentile over its frames.

Usage: python examples/latency_per_run.py [day]      (day as in data/, default 2026-11-11)
"""

import sys

import telerehab_data as td

day = sys.argv[1] if len(sys.argv) > 1 else "2026-11-11"

print(f"{'run':34} {'transport':9} {'frames':>7} {'median (ms)':>12} {'p95 (ms)':>9}")
for run in td.load_runs():
    if run.day != day or not run.completed:
        continue
    latency = run.hands()["perceived_ms"].dropna()   # one value per hand shown by the headset
    print(f"{run.name:34} {run.transport:9} {len(latency):7d} {latency.median():12.1f} {td.p95(latency):9.1f}")
