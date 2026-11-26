"""Summarise runs.jsonl per stage for COSTS.md: calls, cached calls, failures, total/mean latency, list-price cost."""
import json, collections
from common import RUNS
rows = [json.loads(l) for l in open(RUNS, encoding="utf-8")] if RUNS.exists() else []
agg = collections.defaultdict(lambda: dict(calls=0, cached=0, fail=0, secs=0.0, usd=0.0, models=set()))
for r in rows:
    a = agg[r["stage"]]; a["calls"] += 1; a["cached"] += r["cached"]; a["fail"] += (not r["ok"]); a["secs"] += r["latency_s"]
    a["usd"] += r["cost_usd_list"]; a["models"].add(r["model"])
print("| stage | calls | cached | failed | total s | mean s | list-price USD | models |\n|---|---|---|---|---|---|---|---|")
for k, a in agg.items():
    live = max(1, a["calls"] - a["cached"])
    print(f"| {k} | {a['calls']} | {a['cached']} | {a['fail']} | {a['secs']:.1f} | {a['secs'] / live:.1f} | {a['usd']:.3f} | {', '.join(sorted(a['models']))} |")
