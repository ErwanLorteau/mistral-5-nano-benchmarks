"""Runs INSIDE the container (no network). Reads /work/jobs.jsonl, writes /work/out.jsonl."""
import json, subprocess, sys, os, tempfile, multiprocessing as mp

TIMEOUT = 10


def norm(s):
    return [l.strip() for l in s.strip().splitlines()]


def eq_out(got, exp):
    g, e = norm(got), norm(exp)
    if g == e:
        return True
    if len(g) != len(e):
        return False
    for a, b in zip(g, e):
        ta, tb = a.split(), b.split()
        if len(ta) != len(tb):
            return False
        for x, y in zip(ta, tb):
            if x == y:
                continue
            try:
                if abs(float(x) - float(y)) > 1e-6 * max(1, abs(float(y))):
                    return False
            except ValueError:
                return False
    return True


FUNC_HARNESS = r'''
import sys, json
from typing import *
from collections import *
from functools import *
from itertools import *
from heapq import *
from bisect import *
import math, string, re
sys.setrecursionlimit(1000000)
{code}
_inp = open(sys.argv[1]).read()
_args = [json.loads(x) for x in _inp.split("\n") if x.strip()]
_res = getattr(Solution(), "{fn}")(*_args)
print(json.dumps(_res))
'''

STDIN_PRE = "import sys\nsys.setrecursionlimit(1000000)\n"


def run_job(job):
    code = job["code"]
    if not code:
        return {"uid": job["uid"], "passed": False, "reason": "no_code"}
    d = tempfile.mkdtemp()
    fn = job["meta"].get("func_name")
    path = os.path.join(d, "sol.py")
    if fn:
        open(path, "w").write(FUNC_HARNESS.replace("{code}", code).replace("{fn}", fn))
    else:
        open(path, "w").write(STDIN_PRE + code)
    for i, t in enumerate(job["tests"]):
        try:
            if fn:
                ip = os.path.join(d, "in.txt"); open(ip, "w").write(t["input"])
                p = subprocess.run([sys.executable, path, ip], capture_output=True, text=True, timeout=TIMEOUT)
                if p.returncode != 0:
                    return {"uid": job["uid"], "passed": False, "reason": f"runtime@{i}"}
                try:
                    ok = json.loads(p.stdout.strip().splitlines()[-1]) == json.loads(t["output"])
                except Exception:
                    ok = False
            else:
                p = subprocess.run([sys.executable, path], input=t["input"], capture_output=True,
                                   text=True, timeout=TIMEOUT)
                if p.returncode != 0:
                    return {"uid": job["uid"], "passed": False, "reason": f"runtime@{i}"}
                ok = eq_out(p.stdout, t["output"])
            if not ok:
                return {"uid": job["uid"], "passed": False, "reason": f"wrong@{i}"}
        except subprocess.TimeoutExpired:
            return {"uid": job["uid"], "passed": False, "reason": f"timeout@{i}"}
    return {"uid": job["uid"], "passed": True, "reason": "ok"}


if __name__ == "__main__":
    jobs = [json.loads(l) for l in open("/work/jobs.jsonl")]
    with mp.Pool(48) as pool:
        res = pool.map(run_job, jobs, chunksize=1)
    with open("/work/out.jsonl", "w") as f:
        for r in res:
            f.write(json.dumps(r) + "\n")
