"""Usage : python harness/run.py PROFILE BENCH [--limit N] [--repeats R] [--subset N] [--conc C]"""
import argparse, asyncio, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from client import run_items
from tasks import BENCHES

ap = argparse.ArgumentParser()
ap.add_argument("profile"); ap.add_argument("bench")
ap.add_argument("--limit", type=int); ap.add_argument("--repeats", type=int)
ap.add_argument("--subset", type=int); ap.add_argument("--conc", type=int, default=24)
a = ap.parse_args()

load, msgs, score = BENCHES[a.bench]
kw = {}
if a.repeats and a.bench.startswith("aime"): kw["repeats"] = a.repeats
if a.subset and a.bench == "lcb": kw["subset"] = a.subset
if a.subset and a.bench == "mmlupro": kw["per_cat"] = a.subset
items = load(**kw)
if a.limit: items = items[:a.limit]
asyncio.run(run_items(a.profile, a.bench, items, msgs, score, concurrency=a.conc))
