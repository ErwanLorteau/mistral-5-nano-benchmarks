"""Agrège tous les résultats -> results/summary.json + results/summary.md"""
import json, os, glob, math, statistics as st

BENCH_LABEL = {"aime2026": "AIME 2026", "gpqa": "GPQA Diamond", "mmlupro": "MMLU-Pro (350)",
               "ifeval": "IFEval (strict prompt)", "lcb": "LiveCodeBench v6"}
PROFILE_LABEL = {"nano-low": "Mistral 5 Nano (low)", "nano-high": "Mistral 5 Nano (high)",
                 "nano-max": "Mistral 5 Nano (max)", "qwen4-35b-xhigh": "Qwen4 35B A3B (xhigh)",
                 "large4-high": "Mistral Large 4 (high)", "medium35-high": "Mistral Medium 3.5 (high)"}
ORDER = list(PROFILE_LABEL)


def wilson(k, n, z=1.96):
    if n == 0:
        return (0, 0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def load(path):
    return [json.loads(l) for l in open(path)] if os.path.exists(path) else []


summary = {}
for prof_dir in sorted(glob.glob("results/*/")):
    prof = os.path.basename(prof_dir.rstrip("/"))
    S = summary[prof] = {"label": PROFILE_LABEL.get(prof, prof), "benches": {}}
    all_recs = []
    for bench in BENCH_LABEL:
        recs = load(f"{prof_dir}{bench}.jsonl")
        if not recs:
            continue
        ok = [r for r in recs if "error" not in r]
        all_recs += ok
        b = {"n": len(ok), "errors": len(recs) - len(ok),
             "cost_usd": sum(r.get("cost") or 0 for r in ok),
             "mean_out_tokens": st.mean([r["completion_tokens"] or 0 for r in ok]) if ok else None,
             "median_latency_s": st.median([r["latency_s"] for r in ok]) if ok else None,
             "truncated": sum(1 for r in ok if r.get("finish_reason") == "length")}
        score = None
        if bench in ("aime2026", "gpqa", "mmlupro"):
            k = sum(1 for r in ok if r.get("correct"))
            score = k / len(ok) if ok else None
            b["ci95"] = wilson(k, len(ok))
            b["no_answer"] = sum(1 for r in ok if r.get("pred") is None)
        elif bench == "ifeval" and os.path.exists(f"{prof_dir}ifeval_score.json"):
            s = json.load(open(f"{prof_dir}ifeval_score.json"))
            score = s["strict"]["prompt_acc"]; b["detail"] = s
            b["ci95"] = wilson(round(score * s["n"]), s["n"])
        elif bench == "lcb" and os.path.exists(f"{prof_dir}lcb_score.json"):
            s = json.load(open(f"{prof_dir}lcb_score.json"))["score"]
            score = s["all"]["pass@1"]; b["detail"] = s
            b["ci95"] = wilson(round(score * s["all"]["n"]), s["all"]["n"])
        b["score"] = score
        S["benches"][bench] = b
    # débit : tokens de sortie / latence, requêtes > 500 tokens pour limiter le biais TTFT
    tps = [r["completion_tokens"] / r["latency_s"] for r in all_recs
           if (r.get("completion_tokens") or 0) > 500 and r["latency_s"] > 0]
    S["throughput_tok_s_median"] = st.median(tps) if tps else None
    S["total_cost_usd"] = sum(b["cost_usd"] for b in S["benches"].values())
    S["total_requests"] = sum(b["n"] for b in S["benches"].values())
    sc = [b["score"] for b in S["benches"].values() if b["score"] is not None]
    S["mean_score"] = st.mean(sc) if len(sc) == len(BENCH_LABEL) else None

json.dump(summary, open("results/summary.json", "w"), indent=1)

# tableau markdown
profs = [p for p in ORDER if p in summary] + [p for p in summary if p not in ORDER]
L = ["| Benchmark | " + " | ".join(summary[p]["label"] for p in profs) + " |",
     "|---|" + "---:|" * len(profs)]
for bench, lab in BENCH_LABEL.items():
    row = [lab]
    for p in profs:
        b = summary[p]["benches"].get(bench)
        if not b or b["score"] is None:
            row.append("—")
        else:
            lo, hi = b["ci95"]
            row.append(f"**{b['score']*100:.1f}** <sub>±{(hi-lo)*50:.1f}</sub>")
    L.append("| " + " | ".join(row) + " |")
L.append("| Moyenne (5 benchs) | " + " | ".join(
    f"{summary[p]['mean_score']*100:.1f}" if summary[p]["mean_score"] else "—" for p in profs) + " |")
L.append("| Coût total (USD) | " + " | ".join(f"{summary[p]['total_cost_usd']:.2f}" for p in profs) + " |")
L.append("| Débit médian (tok/s) | " + " | ".join(
    f"{summary[p]['throughput_tok_s_median']:.0f}" if summary[p]["throughput_tok_s_median"] else "—" for p in profs) + " |")
L.append("| Tokens de sortie moyens / requête | " + " | ".join(
    f"{st.mean([b['mean_out_tokens'] for b in summary[p]['benches'].values()]):,.0f}".replace(",", " ") for p in profs) + " |")
open("results/summary.md", "w").write("\n".join(L) + "\n")
print("\n".join(L))

# injecte le tableau dans le README
import re
if os.path.exists("README.md"):
    r = open("README.md").read()
    r = re.sub(r"<!-- RESULTS_TABLE -->.*?<!-- /RESULTS_TABLE -->",
               "<!-- RESULTS_TABLE -->\n" + "\n".join(L) + "\n<!-- /RESULTS_TABLE -->", r, flags=re.S)
    open("README.md", "w").write(r)
