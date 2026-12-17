"""Scores IFEval with the official google-research library. Usage: ifeval_eval.py PROFILE"""
import sys, os, json
sys.path.insert(0, "data/gr")
from instruction_following_eval import evaluation_lib as ev

prof = sys.argv[1]
recs = {json.loads(l)["uid"]: json.loads(l) for l in open(f"results/{prof}/ifeval.jsonl")}
inputs = ev.read_prompt_list("data/ifeval.jsonl")
p2r = {}
for inp in inputs:
    r = recs.get(str(inp.key))
    p2r[inp.prompt] = (r or {}).get("content", "") if r and "error" not in r else ""
out = {}
for name, fn in [("strict", ev.test_instruction_following_strict), ("loose", ev.test_instruction_following_loose)]:
    res = [fn(inp, p2r) for inp in inputs]
    prompt_acc = sum(o.follow_all_instructions for o in res) / len(res)
    inst = [x for o in res for x in o.follow_instruction_list]
    out[name] = {"prompt_acc": prompt_acc, "inst_acc": sum(inst) / len(inst)}
out["n"] = len(inputs); out["answered"] = sum(1 for v in p2r.values() if v)
json.dump(out, open(f"results/{prof}/ifeval_score.json", "w"), indent=1)
print(prof, json.dumps(out))
