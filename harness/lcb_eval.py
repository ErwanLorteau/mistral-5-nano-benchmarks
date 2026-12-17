"""Runs a profile's LiveCodeBench code in an isolated Docker container. Usage: lcb_eval.py PROFILE"""
import sys, os, json, subprocess, tempfile, shutil
sys.path.insert(0, os.path.dirname(__file__))
from tasks import load_lcb

prof = sys.argv[1]
recs = [json.loads(l) for l in open(f"results/{prof}/lcb.jsonl")]
recs = [r for r in recs if "error" not in r]
# index des tests (une seule lecture du gros fichier)
want = {r["uid"] for r in recs}
tests = {}
import base64, zlib, pickle
for l in open("data/lcb_test6.jsonl"):
    x = json.loads(l)
    if x["question_id"] in want:
        pub = json.loads(x["public_test_cases"])
        try:
            priv = json.loads(x["private_test_cases"])
        except Exception:
            priv = json.loads(pickle.loads(zlib.decompress(base64.b64decode(x["private_test_cases"].encode()))))
        tests[x["question_id"]] = (pub + priv, json.loads(x["metadata"] or "{}"))
work = tempfile.mkdtemp(prefix="lcb-", dir=os.environ.get("SCRATCH", "/tmp"))
os.chmod(work, 0o777)
with open(f"{work}/jobs.jsonl", "w") as f:
    for r in recs:
        t, m = tests[r["uid"]]
        f.write(json.dumps({"uid": r["uid"], "code": r.get("code"), "tests": t, "meta": m}) + "\n")
shutil.copy(os.path.join(os.path.dirname(__file__), "lcb_runner.py"), f"{work}/runner.py")
subprocess.run([*os.environ.get("DOCKER", "docker").split(), "run", "--rm", "--network", "none", "--cpus", "48", "--memory", "32g",
                "--pids-limit", "4096", "--read-only", "--tmpfs", "/tmp:size=4g",
                "-v", f"{work}:/work", "python:3.12-slim", "python", "/work/runner.py"], check=True)
out = {json.loads(l)["uid"]: json.loads(l) for l in open(f"{work}/out.jsonl")}
meta = {it["uid"]: it for it in load_lcb()}
by = {}
for uid, o in out.items():
    d = meta[uid]["difficulty"]
    by.setdefault(d, []).append(o["passed"]); by.setdefault("all", []).append(o["passed"])
score = {k: {"pass@1": sum(v) / len(v), "n": len(v)} for k, v in by.items()}
json.dump({"score": score, "per_item": out}, open(f"results/{prof}/lcb_score.json", "w"), indent=1)
print(prof, json.dumps(score))
shutil.rmtree(work, ignore_errors=True)
