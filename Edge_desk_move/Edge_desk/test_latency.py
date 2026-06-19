"""
test_latency.py
Measures round-trip latency between the Edge app and the cloud server.
Hits /health repeatedly (no database writes, safe to run many times).

Usage:
    python test_latency.py [N]      # N = number of requests, default 30
"""
import os
import sys
import time
import csv
import statistics
from datetime import datetime

import requests

import config as cfg

N = int(sys.argv[1]) if len(sys.argv) > 1 else 30
URL = f"{cfg.FLASK_BASE_URL}/health"

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "test_results")
os.makedirs(RESULTS_DIR, exist_ok=True)
OUT_CSV = os.path.join(RESULTS_DIR, f"latency_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")

print(f"Target: {URL}")
print(f"Requests: {N}\n")

results = []

for i in range(1, N + 1):
    t0 = time.perf_counter()
    try:
        resp = requests.get(URL, timeout=10)
        elapsed_ms = (time.perf_counter() - t0) * 1000
        ok = resp.status_code == 200
        results.append({
            "n": i,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "latency_ms": round(elapsed_ms, 1),
            "status_code": resp.status_code,
            "ok": ok,
        })
        print(f"[{i:>3}/{N}] {elapsed_ms:7.1f} ms   status={resp.status_code}")
    except requests.RequestException as e:
        elapsed_ms = (time.perf_counter() - t0) * 1000
        results.append({
            "n": i,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "latency_ms": round(elapsed_ms, 1),
            "status_code": "ERROR",
            "ok": False,
        })
        print(f"[{i:>3}/{N}] FAILED — {e}")
    time.sleep(0.3)   # avoid hammering the server

# ── Save CSV ──────────────────────────────────────────────────────────────────

with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["n", "timestamp", "latency_ms", "status_code", "ok"])
    writer.writeheader()
    writer.writerows(results)

# ── Summary ───────────────────────────────────────────────────────────────────

ok_latencies = [r["latency_ms"] for r in results if r["ok"]]
fail_count = sum(1 for r in results if not r["ok"])

print("\n" + "=" * 50)
print("LATENCY TEST SUMMARY")
print("=" * 50)
print(f"Total requests : {N}")
print(f"Successful     : {len(ok_latencies)}")
print(f"Failed         : {fail_count}")
if ok_latencies:
    print(f"Average        : {statistics.mean(ok_latencies):.1f} ms")
    print(f"Median         : {statistics.median(ok_latencies):.1f} ms")
    print(f"Min            : {min(ok_latencies):.1f} ms")
    print(f"Max            : {max(ok_latencies):.1f} ms")
    if len(ok_latencies) > 1:
        print(f"Std dev        : {statistics.stdev(ok_latencies):.1f} ms")
print(f"\nSaved to: {OUT_CSV}")
