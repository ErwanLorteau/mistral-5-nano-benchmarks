"""Builds the PNG infographics in figures/ from results/summary.json and reference/."""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

os.makedirs("figures", exist_ok=True)
S = json.load(open("results/summary.json"))
AA = json.load(open("reference/aa_index.json"))["models"]

# Dark theme (reference dataviz palette, dark mode)
BG, PANEL = "#141414", "#191919"
TXT, TXT2, GRID = "#efefef", "#9c9c9c", "#2e2e2e"
# ordinal blue ramp for efforts low < high < max
EFF = {"nano-low": "#84b9f3", "nano-high": "#338ced", "nano-max": "#1757ac"}
EFF_LABEL = {"nano-low": "low", "nano-high": "high", "nano-max": "max"}
ACCENT = "#e76624"  # orange (dark slot 2): highlights Mistral 5 Nano
NEUTRAL = "#5a5a5a"
BENCHES = [("aime2026", "AIME 2026"), ("gpqa", "GPQA Diamond"), ("lcb", "LiveCodeBench v6"),
           ("ifeval", "IFEval (strict)"), ("mmlupro", "MMLU-Pro")]
FOOT = "Independent measurements via OpenRouter · open harness · Dec 17, 2026"

plt.rcParams["text.parse_math"] = False
plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": TXT, "axes.labelcolor": TXT2,
                     "xtick.color": TXT2, "ytick.color": TXT, "axes.edgecolor": GRID})


def frame(fig, title, subtitle, foot=FOOT):
    fig.patch.set_facecolor(BG)
    fig.text(0.04, 0.95, title, fontsize=22, weight="bold", va="top")
    fig.text(0.04, 0.895, subtitle, fontsize=12.5, color=TXT2, va="top")
    fig.text(0.04, 0.025, foot, fontsize=9.5, color=TXT2)


def style(ax):
    ax.set_facecolor(BG)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(length=0)
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)


# ---------- 1. Scores by benchmark and effort ----------
profs = [p for p in ("nano-low", "nano-high", "nano-max") if p in S]
fig = plt.figure(figsize=(12, 6.75), dpi=200)
frame(fig, "Mistral 5 Nano: scores by reasoning effort",
      "pass@1 (%) · whiskers = 95% confidence interval (Wilson) · 6.7B active / 95.2B MoE · $0.05 / $0.15 per M tokens")
ax = fig.add_axes([0.2, 0.12, 0.76, 0.7]); style(ax)
h = 0.26
for i, (b, lab) in enumerate(BENCHES):
    for j, p in enumerate(profs):
        d = S[p]["benches"].get(b, {})
        if d.get("score") is None:
            continue
        y = i + (j - 1) * (h + 0.02)
        v = d["score"] * 100; lo, hi = (x * 100 for x in d["ci95"])
        ax.barh(y, v, height=h, color=EFF[p], edgecolor=BG, linewidth=2)
        ax.plot([lo, hi], [y, y], color=TXT2, lw=1, alpha=0.7)
        ax.text(hi + 0.5, y, f"{v:.1f}", va="center",
                fontsize=9.5 if p != "nano-max" else 11, color=TXT if p == "nano-max" else TXT2,
                weight="bold" if p == "nano-max" else "normal")
ax.set_yticks(range(len(BENCHES))); ax.set_yticklabels([l for _, l in BENCHES], fontsize=12.5)
ax.invert_yaxis(); ax.set_xlim(60, 106); ax.set_xticks(range(60, 101, 10))
ax.set_xticklabels([f"{x}%" for x in range(60, 101, 10)])
handles = [plt.Rectangle((0, 0), 1, 1, color=EFF[p]) for p in profs]
ax.legend(handles, [f"effort {EFF_LABEL[p]}" for p in profs], loc="lower left", frameon=False,
          ncol=3, bbox_to_anchor=(0, 1.0), fontsize=11, labelcolor=TXT)
fig.text(0.2, 0.065, "Axis truncated at 60% for readability.", fontsize=9, color=TXT2)
fig.savefig("figures/01_scores_by_effort.png", facecolor=BG); plt.close(fig)

# ---------- 2. Summary card ----------
m = S.get("nano-max")
if m:
    fig = plt.figure(figsize=(12, 6.75), dpi=200)
    frame(fig, "Mistral 5 Nano (max effort) in 6 numbers",
          f"Public, reproducible suite · {m['total_requests']:,} requests · raw results and code published")
    tiles = [(f"{m['benches']['aime2026']['score']*100:.1f}%", "AIME 2026", "30 problems × 4 samples"),
             (f"{m['benches']['gpqa']['score']*100:.1f}%", "GPQA Diamond", "198 questions"),
             (f"{m['benches']['lcb']['score']*100:.1f}%" if m['benches']['lcb']['score'] else "—",
              "LiveCodeBench v6", "175 problems, sandboxed"),
             (f"{m['benches']['ifeval']['score']*100:.1f}%" if m['benches']['ifeval']['score'] else "—",
              "IFEval strict", "541 prompts"),
             (f"${m['total_cost_usd']:.2f}", "full-suite cost", "all requests, max effort"),
             (f"{m['throughput_tok_s_median']:.0f} tok/s", "median throughput", "under load (32 parallel requests)")]
    for k, (big, lab, sub) in enumerate(tiles):
        c, r = k % 3, k // 3
        x0, y0 = 0.04 + c * 0.315, 0.47 - r * 0.37
        fig.patches.append(FancyBboxPatch((x0, y0), 0.295, 0.33, boxstyle="round,pad=0,rounding_size=0.015",
                                          transform=fig.transFigure, facecolor=PANEL, edgecolor=GRID))
        fig.text(x0 + 0.02, y0 + 0.2, big, fontsize=34, weight="bold",
                 color=ACCENT if k < 4 else TXT)
        fig.text(x0 + 0.02, y0 + 0.11, lab, fontsize=13.5)
        fig.text(x0 + 0.02, y0 + 0.055, sub, fontsize=10.5, color=TXT2)
    fig.savefig("figures/00_summary.png", facecolor=BG); plt.close(fig)

# ---------- 3. Cost of reasoning: tokens and cost by effort ----------
fig = plt.figure(figsize=(12, 6.75), dpi=200)
frame(fig, "The price of thinking",
      "Mean score (5 benchmarks) vs. full-suite cost, by reasoning effort")
ax = fig.add_axes([0.1, 0.13, 0.85, 0.68]); style(ax); ax.grid(axis="y", color=GRID, lw=0.8)
for p in profs:
    d = S[p]
    if d["mean_score"] is None:
        continue
    toks = sum(b["mean_out_tokens"] * b["n"] for b in d["benches"].values()) / d["total_requests"]
    ax.scatter(d["total_cost_usd"], d["mean_score"] * 100, s=260, color=EFF[p], edgecolor=BG, linewidth=2, zorder=3)
    ax.annotate(f"effort {EFF_LABEL[p]}\n{d['mean_score']*100:.1f}% · ${d['total_cost_usd']:.2f}\n"
                f"{toks:,.0f} tokens/response",
                (d["total_cost_usd"], d["mean_score"] * 100), xytext=(14, -8), textcoords="offset points",
                fontsize=11, color=TXT, va="top")
xs = [S[p]["total_cost_usd"] for p in profs if S[p]["mean_score"]]
ys = [S[p]["mean_score"] * 100 for p in profs if S[p]["mean_score"]]
ax.plot(xs, ys, color=TXT2, lw=1, ls="--", zorder=2)
ax.set_xlabel("Full-suite cost (USD, OpenRouter pricing)", fontsize=11)
ax.set_ylabel("Mean score (%)", fontsize=11)
ax.set_xlim(0, max(xs) * 1.35 if xs else 1); ax.set_ylim(min(ys) - 3 if ys else 80, 100)
fig.savefig("figures/02_cost_vs_score.png", facecolor=BG); plt.close(fig)

# ---------- 4. Artificial Analysis Intelligence Index context ----------
rows = sorted(((k, v["index"]) for k, v in AA.items() if v.get("index") is not None), key=lambda x: x[1])
NANO_AA = 35.7  # self-reported by Mistral (HF card), run by AA for Mistral, not yet published by AA
rows = sorted(rows + [("Mistral 5 Nano (Max) *", NANO_AA)], key=lambda x: x[1])
fig = plt.figure(figsize=(12, 6.75), dpi=200)
frame(fig, "The field: Artificial Analysis Intelligence Index v5",
      "Scores published by Artificial Analysis · * Nano: score reported by Mistral (model card), not yet published by AA",
      foot="Source: artificialanalysis.ai model pages, retrieved Dec 17, 2026 · v5 is a private agentic suite, not comparable to our measurements")
ax = fig.add_axes([0.27, 0.12, 0.68, 0.72]); style(ax)
for i, (k, v) in enumerate(rows):
    nano = k.startswith("Mistral 5 Nano")
    col = ACCENT if k.startswith("Mistral") else NEUTRAL
    ax.barh(i, v, height=0.62, color=col, edgecolor=TXT if nano else BG, linewidth=1.5 if nano else 2,
            hatch="//" if nano else None)
    p = 0.15 if nano else AA[k].get("price_out")
    ax.text(v + 0.4, i, f"{v}" + (f"   ·  ${p:.2f}/M output" if p else ""), va="center", fontsize=10.5, color=TXT2)
ax.set_yticks(range(len(rows))); ax.set_yticklabels([k for k, _ in rows], fontsize=11)
for t in ax.get_yticklabels():
    if t.get_text().startswith("Mistral 5 Nano"): t.set_weight("bold")
ax.set_xlim(0, 48)
ax.legend([plt.Rectangle((0, 0), 1, 1, color=ACCENT), plt.Rectangle((0, 0), 1, 1, color=NEUTRAL)],
          ["Mistral AI", "other labs"], loc="lower right", frameon=False, labelcolor=TXT, fontsize=10.5)
fig.savefig("figures/03_aa_index_context.png", facecolor=BG); plt.close(fig)
print("figures:", sorted(os.listdir("figures")))

# ---------- 5. GPQA Diamond comparison (third-party: Epoch AI first, else AA) ----------
EXT = [("DeepSeek V4.1 Flash (1017, max)", 93.18, "Epoch"), ("Qwen3.8-Flash-Next", 92.3, "AA"),
       ("GPT-6 Luna (max)", 90.47, "Epoch"), ("GLM-5.3-Flash (max)", 90.15, "Epoch"),
       ("Claude Haiku 5.5 (max)", 89.65, "Epoch"), ("Qwen3.8 27B (xhigh)", 89.20, "Epoch"),
       ("Mistral Large 4 (high, API)", 88.07, "Epoch"), ("Qwen4 35B A3B (xhigh)", 88.01, "Epoch"),
       ("Qwen3.6 27B", 85.86, "Epoch"), ("Qwen3.6 35B A3B", 83.84, "Epoch"),
       ("Qwen3.5 35B A3B", 83.46, "Epoch"), ("Gemini 3.5 Flash-Lite (high)", 83.33, "Epoch"),
       ("Mistral Small 4 (reasoning)", 76.9, "AA"), ("Mistral Medium 3.5", 74.8, "AA")]
ours = [(f"Mistral 5 Nano ({EFF_LABEL[p]})", S[p]["benches"]["gpqa"]["score"] * 100, p)
        for p in ("nano-low", "nano-high", "nano-max") if p in S and S[p]["benches"].get("gpqa")]
rows = sorted([(n, v, src) for n, v, src in EXT] + ours, key=lambda x: x[1])
fig = plt.figure(figsize=(12, 7.5), dpi=200)
frame(fig, "GPQA Diamond: Mistral 5 Nano vs. its class",
      "Accuracy (%, axis from 60%) · Nano: our runs (198 questions) · others: third-party runs by Epoch AI or Artificial Analysis",
      foot="Different harnesses: gaps under 3 points are not significant · sources: epoch.ai/benchmarks/gpqa-diamond, artificialanalysis.ai · Dec 17, 2026")
ax = fig.add_axes([0.3, 0.1, 0.62, 0.74]); style(ax)
for i, (n, v, src) in enumerate(rows):
    nano = src in EFF
    ax.barh(i, v, height=0.66, color=EFF[src] if nano else NEUTRAL, edgecolor=BG, linewidth=1.5)
    ax.text(v + 0.4, i, f"{v:.1f}" + ("" if nano else f"  {src}"), va="center", fontsize=9.5,
            color=TXT if nano else TXT2, weight="bold" if src == "nano-max" else "normal")
ax.set_yticks(range(len(rows))); ax.set_yticklabels([n for n, _, _ in rows], fontsize=10)
for t, (_, _, src) in zip(ax.get_yticklabels(), rows):
    if src in EFF: t.set_weight("bold")
ax.set_xlim(60, 100); ax.set_xticks(range(60, 101, 10)); ax.set_xticklabels([f"{x}%" for x in range(60, 101, 10)])
fig.savefig("figures/04_gpqa_comparison.png", facecolor=BG); plt.close(fig)

# ---------- 6. Architecture (official params.json + HF card) ----------
P = json.load(open("reference/nano_params.json"))
pattern = P["hybrid_layer_pattern"]
TYPES = {"M": ("GDP · linear attention (Gated DeltaProduct)", "#338ced"),
         "*": ("Full sparse attention (DSA, MQA, NoPE)", "#e76624"),
         "E": ("MoE: 512 experts, top-10 + 1 shared", "#00a888"),
         "-": ("Dense MLP", "#d28e05")}
fig = plt.figure(figsize=(12, 6.75), dpi=200)
frame(fig, "Mistral 5 Nano: under the hood",
      "95.2B parameters · 6.7B active per token · hybrid linear attention / sparse attention / MoE",
      foot="Source: params.json and official model card, mistralai/NemoChonk-Nano-95B-A7B-Preview (Hugging Face) · Dec 17, 2026")
# stack of 72 sublayers
ax = fig.add_axes([0.04, 0.56, 0.92, 0.25]); ax.axis("off")
for k, c in enumerate(pattern):
    ax.add_patch(plt.Rectangle((k, 0), 0.86, 1, color=TYPES[c][1], lw=0))
ax.set_xlim(-0.2, len(pattern)); ax.set_ylim(-1.6, 1.6)
ax.text(0, 1.25, "72 sublayers, input (left) to output (right)", fontsize=12, weight="bold", color=TXT)
from collections import Counter
cnt = Counter(pattern)
for j, (c, (lab, col)) in enumerate(TYPES.items()):
    x = (j % 2) * 36; yy = -0.75 - (j // 2) * 0.7
    ax.add_patch(plt.Rectangle((x, yy), 0.9, 0.45, color=col, lw=0))
    ax.text(x + 1.4, yy + 0.22, f"{cnt[c]} × {lab}", fontsize=10, color=TXT, va="center")
# expert grid: 512 cells, 10 active + 1 shared
ax2 = fig.add_axes([0.04, 0.09, 0.36, 0.38]); ax2.axis("off")
import random as _r
act = set(_r.Random(3).sample(range(512), 10))
for e in range(512):
    r_, c_ = divmod(e, 32)
    ax2.add_patch(plt.Rectangle((c_, -r_), 0.8, 0.8, color="#00a888" if e in act else "#2e2e2e", lw=0))
ax2.add_patch(plt.Rectangle((33.2, -15), 1.6, 15.8, color="#00a888", lw=0))
ax2.text(34, -16.2, "shared", fontsize=8.5, color=TXT2, ha="center", va="top")
ax2.set_xlim(-0.2, 35.5); ax2.set_ylim(-17.5, 3)
ax2.text(0, 1.6, "Routing: 10 of 512 experts (+1 shared)", fontsize=11.5, weight="bold", color=TXT)
# spec sheet
specs = [("Attention", "8 DSA layers (top-2048, MQA, no RoPE) + 32 linear GDP"),
         ("Context", "1M tokens · FP8 KV cache"),
         ("Prediction", "multi-token (MTP), 3 tokens ahead → speculative decoding"),
         ("Precision", "experts in MXFP4, rest in FP8 · fits on 1 H100/H200"),
         ("Vision", "30-layer encoder, 14 px patches, images up to 1540 px"),
         ("Training", "21T tokens (14.7T + 6.3T), Muon optimizer, with NVIDIA"),
         ("License", "open weights · modified MIT (limits: >$1B revenue, MaaS)")]
for k, (a, b) in enumerate(specs):
    y = 0.43 - k * 0.05
    fig.text(0.44, y, a.upper(), fontsize=8.5, color=TXT2, weight="bold")
    fig.text(0.56, y, b, fontsize=10.5, color=TXT)
fig.savefig("figures/05_architecture.png", facecolor=BG); plt.close(fig)

# ---------- 7. Active vs total parameters ----------
PARAMS = [("Mistral 5 Nano", 95.2, 6.7), ("Mistral 5 Flash", 422, 24), ("Mistral Small 4", 119, 6.5),
          ("Mistral Large 4", 1100, 52), ("Qwen4 35B A3B", 35, 3), ("Qwen3.8-Flash-Next", 125, 6),
          ("MiMo-V2.6-Flash", 309, 15), ("GLM-5.3-Flash", 320, 18), ("MiniMax-M3.1-Flash", 428, 23),
          ("Inkling 2 Small", 594, 17)]
fig = plt.figure(figsize=(12, 6.75), dpi=200)
frame(fig, "Total vs. active parameters",
      "Recent MoE models in the class · log scales",
      foot="Sources: model cards (lab-reported; Qwen figures exclude n-gram embeddings and MTP heads), Artificial Analysis · Dec 17, 2026")
ax = fig.add_axes([0.08, 0.13, 0.88, 0.7]); style(ax); ax.grid(axis="y", color=GRID, lw=0.8)
ax.set_xscale("log"); ax.set_yscale("log")
off = {"Mistral 5 Flash": (-10, 8, "right"), "MiniMax-M3.1-Flash": (9, -2, "left"),
       "Mistral 5 Nano": (-12, 8, "right"), "Mistral Small 4": (6, 10, "left"),
       "Qwen3.8-Flash-Next": (6, -18, "left"), "Mistral Large 4": (-10, 6, "right"),
       "GLM-5.3-Flash": (-9, 6, "right"), "MiMo-V2.6-Flash": (9, -8, "left")}
for n, tot, a in PARAMS:
    is5 = n.startswith("Mistral 5")
    ax.scatter(tot, a, s=200 if is5 else 90, color=ACCENT if is5 else NEUTRAL, edgecolor=BG, linewidth=2, zorder=3)
    dx, dy, ha = off.get(n, (9, -4, "left"))
    ax.annotate(f"{n}  ({tot:g}B / {a:g}B)", (tot, a), xytext=(dx, dy), textcoords="offset points",
                fontsize=11 if is5 else 10, color=TXT if is5 else TXT2, weight="bold" if is5 else "normal", ha=ha)
from matplotlib.ticker import NullFormatter, FuncFormatter
ax.set_xlim(25, 2500); ax.set_ylim(2, 90)
ax.set_xticks([30, 100, 300, 1000]); ax.set_yticks([3, 5, 10, 20, 50])
fmt = FuncFormatter(lambda v, _: f"{v:g}")
ax.xaxis.set_major_formatter(fmt); ax.yaxis.set_major_formatter(fmt)
ax.xaxis.set_minor_formatter(NullFormatter()); ax.yaxis.set_minor_formatter(NullFormatter())
ax.tick_params(which="minor", length=0)
ax.set_xlabel("Total parameters (billions)", fontsize=11); ax.set_ylabel("Active parameters (billions)", fontsize=11)
fig.savefig("figures/06_active_vs_total_params.png", facecolor=BG); plt.close(fig)

# ---------- 8. AA Index breakdown (figures reported by Mistral) ----------
CARD = {  # Mistral 5 Nano HF card: AA Intelligence Index v5.0.2, columns as published
 "AA-Briefcase": (54.6, 51.4, 49.4, 53.2), "AutomationBench": (70.2, 45.6, 57.9, 55.9),
 "GDP.pdf": (23.6, 25.2, 15.6, 15.6), "FrontierCode 2.0": (28.2, 25.4, 16.1, 27.1),
 "Terminal-Bench 4.1": (32.8, 13.6, 21.2, 24.2), "TB-Science": (18.1, 5.7, 5.2, 7.1),
 "CritPt v2 Hard": (40.0, 35.0, 13.5, 24.5), "Omniscience (accuracy)": (19.7, 33.8, 18.9, 23.5),
 "Omniscience (non-halluc.)": (82.4, 73.3, 79.6, 53.2), "HLE-Diamond": (24.6, 28.7, 11.1, 16.3)}
MODELS = [("Mistral 5 Nano (Max)", ACCENT), ("Inkling 2 Small", "#338ced"),
          ("Qwen4 35B A3B (xhigh)", "#00a888"), ("Qwen3.8-Flash-Next", "#d28e05")]
fig = plt.figure(figsize=(12, 6.75), dpi=200)
frame(fig, "AA Intelligence Index v5: the breakdown reported by Mistral",
      "Index total: Nano 35.7 · Inkling 2 Small 30.7 · Qwen3.8-Flash-Next 28.2 · Qwen4 35B 24.7",
      foot="Source: Mistral model card (self-reported; run by Artificial Analysis per Mistral, not yet on artificialanalysis.ai) · Dec 17, 2026")
ax = fig.add_axes([0.22, 0.1, 0.74, 0.68]); style(ax)
names = list(CARD); hh = 0.2
for i, n in enumerate(names):
    for j, (mn, col) in enumerate(MODELS):
        v = CARD[n][j]; y = i + (j - 1.5) * hh
        ax.barh(y, v, height=hh - 0.02, color=col, edgecolor=BG, linewidth=1)
        if j == 0: ax.text(v + 0.8, y, f"{v:g}", va="center", fontsize=9, color=TXT, weight="bold")
ax.set_yticks(range(len(names))); ax.set_yticklabels(names, fontsize=10.5); ax.invert_yaxis()
ax.set_xlim(0, 92)
ax.legend([plt.Rectangle((0, 0), 1, 1, color=c) for _, c in MODELS], [m for m, _ in MODELS],
          loc="lower left", bbox_to_anchor=(0, 1.0), ncol=4, frameon=False, labelcolor=TXT, fontsize=10)
fig.savefig("figures/07_aa_breakdown_mistral_card.png", facecolor=BG); plt.close(fig)
print("ok 05 06 07")
