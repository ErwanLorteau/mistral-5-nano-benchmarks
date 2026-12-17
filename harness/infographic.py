"""Génère les infographies PNG dans figures/ à partir de results/summary.json et reference/."""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

os.makedirs("figures", exist_ok=True)
S = json.load(open("results/summary.json"))
AA = json.load(open("reference/aa_index.json"))["models"]

# Thème sombre (palette de référence dataviz, mode dark)
BG, PANEL = "#141414", "#191919"
TXT, TXT2, GRID = "#efefef", "#9c9c9c", "#2e2e2e"
# rampe ordinale bleue pour les efforts low < high < max
EFF = {"nano-low": "#84b9f3", "nano-high": "#338ced", "nano-max": "#1757ac"}
EFF_LABEL = {"nano-low": "low", "nano-high": "high", "nano-max": "max"}
ACCENT = "#e76624"  # orange (slot 2 dark) : met en avant Mistral 5 Nano
NEUTRAL = "#5a5a5a"
BENCHES = [("aime2026", "AIME 2026"), ("gpqa", "GPQA Diamond"), ("lcb", "LiveCodeBench v6"),
           ("ifeval", "IFEval (strict)"), ("mmlupro", "MMLU-Pro")]
FOOT = "Mesures indépendantes via OpenRouter · harnais ouvert · 17 déc. 2026"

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


# ---------- 1. Scores par benchmark et par effort ----------
profs = [p for p in ("nano-low", "nano-high", "nano-max") if p in S]
fig = plt.figure(figsize=(12, 6.75), dpi=200)
frame(fig, "Mistral 5 Nano : scores par niveau de raisonnement",
      "pass@1 (%) · barres = intervalle de confiance 95 % (Wilson) · 7B actifs / 95B MoE · 0,05 $ / 0,15 $ par M tokens")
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
ax.set_xticklabels([f"{x} %" for x in range(60, 101, 10)])
handles = [plt.Rectangle((0, 0), 1, 1, color=EFF[p]) for p in profs]
ax.legend(handles, [f"effort {EFF_LABEL[p]}" for p in profs], loc="lower left", frameon=False,
          ncol=3, bbox_to_anchor=(0, 1.0), fontsize=11, labelcolor=TXT)
fig.text(0.2, 0.065, "Axe tronqué à 60 % pour lisibilité.", fontsize=9, color=TXT2)
fig.savefig("figures/01_scores_par_effort.png", facecolor=BG); plt.close(fig)

# ---------- 2. Carte récap (hero) ----------
m = S.get("nano-max")
if m:
    fig = plt.figure(figsize=(12, 6.75), dpi=200)
    frame(fig, "Mistral 5 Nano (effort max) en 6 chiffres",
          f"Suite publique reproductible · {m['total_requests']:,} requêtes · résultats bruts et code publiés".replace(",", " "))
    tiles = [(f"{m['benches']['aime2026']['score']*100:.1f} %", "AIME 2026", "30 problèmes × 4 tirages"),
             (f"{m['benches']['gpqa']['score']*100:.1f} %", "GPQA Diamond", "198 questions"),
             (f"{m['benches']['lcb']['score']*100:.1f} %" if m['benches']['lcb']['score'] else "—",
              "LiveCodeBench v6", "175 problèmes, sandbox"),
             (f"{m['benches']['ifeval']['score']*100:.1f} %" if m['benches']['ifeval']['score'] else "—",
              "IFEval strict", "541 prompts"),
             (f"{m['total_cost_usd']:.2f} $", "coût total de la suite", "toutes les requêtes, effort max"),
             (f"{m['throughput_tok_s_median']:.0f} tok/s", "débit médian", "sous charge (32 requêtes //)")]
    for k, (big, lab, sub) in enumerate(tiles):
        c, r = k % 3, k // 3
        x0, y0 = 0.04 + c * 0.315, 0.47 - r * 0.37
        fig.patches.append(FancyBboxPatch((x0, y0), 0.295, 0.33, boxstyle="round,pad=0,rounding_size=0.015",
                                          transform=fig.transFigure, facecolor=PANEL, edgecolor=GRID))
        fig.text(x0 + 0.02, y0 + 0.2, big, fontsize=34, weight="bold",
                 color=ACCENT if k < 4 else TXT)
        fig.text(x0 + 0.02, y0 + 0.11, lab, fontsize=13.5)
        fig.text(x0 + 0.02, y0 + 0.055, sub, fontsize=10.5, color=TXT2)
    fig.savefig("figures/00_hero.png", facecolor=BG); plt.close(fig)

# ---------- 3. Coût du raisonnement : tokens et coût par effort ----------
fig = plt.figure(figsize=(12, 6.75), dpi=200)
frame(fig, "Le prix de la réflexion",
      "Score moyen (5 benchmarks) en fonction du coût de la suite complète, par niveau d'effort")
ax = fig.add_axes([0.1, 0.13, 0.85, 0.68]); style(ax); ax.grid(axis="y", color=GRID, lw=0.8)
for p in profs:
    d = S[p]
    if d["mean_score"] is None:
        continue
    toks = sum(b["mean_out_tokens"] * b["n"] for b in d["benches"].values()) / d["total_requests"]
    ax.scatter(d["total_cost_usd"], d["mean_score"] * 100, s=260, color=EFF[p], edgecolor=BG, linewidth=2, zorder=3)
    ax.annotate(f"effort {EFF_LABEL[p]}\n{d['mean_score']*100:.1f} % · {d['total_cost_usd']:.2f} $\n"
                f"{toks:,.0f} tokens/réponse".replace(",", " "),
                (d["total_cost_usd"], d["mean_score"] * 100), xytext=(14, -8), textcoords="offset points",
                fontsize=11, color=TXT, va="top")
xs = [S[p]["total_cost_usd"] for p in profs if S[p]["mean_score"]]
ys = [S[p]["mean_score"] * 100 for p in profs if S[p]["mean_score"]]
ax.plot(xs, ys, color=TXT2, lw=1, ls="--", zorder=2)
ax.set_xlabel("Coût total de la suite (USD, prix OpenRouter)", fontsize=11)
ax.set_ylabel("Score moyen (%)", fontsize=11)
ax.set_xlim(0, max(xs) * 1.35 if xs else 1); ax.set_ylim(min(ys) - 3 if ys else 80, 100)
fig.savefig("figures/02_cout_vs_score.png", facecolor=BG); plt.close(fig)

# ---------- 4. Contexte Artificial Analysis Intelligence Index ----------
rows = sorted(((k, v["index"]) for k, v in AA.items() if v.get("index") is not None), key=lambda x: x[1])
fig = plt.figure(figsize=(12, 6.75), dpi=200)
frame(fig, "Le terrain de jeu : Artificial Analysis Intelligence Index v5",
      "Scores publiés par Artificial Analysis (17 déc. 2026). Mistral 5 Nano n'y figure pas encore.",
      foot="Source : artificialanalysis.ai, pages modèles, relevé le 17 déc. 2026 · suite v5 privée et agentique, non comparable à nos mesures")
ax = fig.add_axes([0.27, 0.12, 0.68, 0.72]); style(ax)
for i, (k, v) in enumerate(rows):
    col = ACCENT if k.startswith("Mistral") else NEUTRAL
    ax.barh(i, v, height=0.62, color=col, edgecolor=BG, linewidth=2)
    p = AA[k].get("price_out")
    ax.text(v + 0.4, i, f"{v}" + (f"   ·  {p:.2f} $/M sortie" if p else ""), va="center", fontsize=10.5, color=TXT2)
ax.set_yticks(range(len(rows))); ax.set_yticklabels([k for k, _ in rows], fontsize=11)
ax.set_xlim(0, 48)
ax.legend([plt.Rectangle((0, 0), 1, 1, color=ACCENT), plt.Rectangle((0, 0), 1, 1, color=NEUTRAL)],
          ["Mistral AI", "autres labos"], loc="lower right", frameon=False, labelcolor=TXT, fontsize=10.5)
fig.savefig("figures/03_aa_index_contexte.png", facecolor=BG); plt.close(fig)
print("figures:", sorted(os.listdir("figures")))

# ---------- 5. Comparaison GPQA Diamond (seul benchmark commun avec des sources tierces) ----------
ext = [(k, v["gpqa"]) for k, v in AA.items() if v.get("gpqa") is not None]
ours = [(f"Mistral 5 Nano ({EFF_LABEL[p]})", S[p]["benches"]["gpqa"]["score"] * 100, p)
        for p in ("nano-low", "nano-high", "nano-max") if p in S and S[p]["benches"].get("gpqa")]
rows = sorted([(n, v, None) for n, v in ext] + ours, key=lambda x: x[1])
fig = plt.figure(figsize=(12, 6.75), dpi=200)
frame(fig, "GPQA Diamond : Mistral 5 Nano face à sa catégorie",
      "Exactitude (%) · Nano : nos mesures (198 questions) · autres : mesures Artificial Analysis",
      foot="Protocoles proches (même format de prompt QCM) mais harnais différents : écarts < 3 points non significatifs · 17 déc. 2026")
ax = fig.add_axes([0.3, 0.12, 0.65, 0.72]); style(ax)
for i, (n, v, p) in enumerate(rows):
    col = EFF[p] if p else NEUTRAL
    ax.barh(i, v, height=0.62, color=col, edgecolor=BG, linewidth=2)
    ax.text(v + 0.6, i, f"{v:.1f}", va="center", fontsize=11, color=TXT if p else TXT2,
            weight="bold" if p == "nano-max" else "normal")
ax.set_yticks(range(len(rows)))
ax.set_yticklabels([n for n, _, _ in rows], fontsize=11)
for t, (_, _, p) in zip(ax.get_yticklabels(), rows):
    if p: t.set_weight("bold")
ax.set_xlim(40, 100); ax.set_xticks(range(40, 101, 10)); ax.set_xticklabels([f"{x} %" for x in range(40, 101, 10)])
fig.text(0.3, 0.065, "Axe tronqué à 40 %.", fontsize=9, color=TXT2)
fig.savefig("figures/04_gpqa_comparaison.png", facecolor=BG); plt.close(fig)

# ---------- 6. Architecture : fiche technique + paramètres actifs vs totaux ----------
PARAMS = [  # (nom, total B, actifs B, source)
    ("Mistral 5 Nano", 95, 7, "OpenRouter"), ("Mistral 5 Flash", 422, 24, "OpenRouter"),
    ("Mistral Small 4", 119, 6.5, "AA"), ("Mistral Large 4", 1100, 52, "AA"),
    ("Qwen4 35B A3B", 35, 3, "AA"), ("Qwen3.8-Flash-Next", 176, 6, "AA"),
    ("MiMo-V2.6-Flash", 309, 15, "AA"), ("GLM-5.3-Flash", 320, 18, "AA"),
    ("MiniMax-M3.1-Flash", 428, 23, "AA"),
]
fig = plt.figure(figsize=(12, 6.75), dpi=200)
frame(fig, "Mistral 5 Nano : architecture",
      "Mixture-of-Experts à activation clairsemée · seuls ~7 % des poids travaillent pour chaque token",
      foot="Sources : fiche OpenRouter du modèle, Artificial Analysis · nombre d'experts et de couches non publiés à ce jour · 17 déc. 2026")
# fiche technique (colonne gauche)
specs = [("Paramètres", "95B au total · 7B actifs"), ("Type", "MoE, raisonnement obligatoire"),
         ("Efforts", "low · high (défaut) · max"), ("Contexte", "1 048 576 tokens"),
         ("Sortie max", "262 144 tokens"), ("Entrées", "texte + image"),
         ("Outils", "function calling, JSON structuré"), ("Poids", "fermés (API)"),
         ("Prix", "0,0525 $ / 0,15 $ par M · cache 0,006 $")]
fig.patches.append(FancyBboxPatch((0.04, 0.1), 0.36, 0.72, boxstyle="round,pad=0,rounding_size=0.015",
                                  transform=fig.transFigure, facecolor=PANEL, edgecolor=GRID))
for k, (a, b) in enumerate(specs):
    y = 0.765 - k * 0.074
    fig.text(0.06, y, a.upper(), fontsize=9, color=TXT2, weight="bold")
    fig.text(0.06, y - 0.032, b, fontsize=12.5, color=TXT)
# barre de sparsité
ax0 = fig.add_axes([0.46, 0.7, 0.5, 0.06]); ax0.axis("off")
ax0.barh(0, 95, color="#2e2e2e", height=1); ax0.barh(0, 7, color=ACCENT, height=1)
ax0.set_xlim(0, 95)
fig.text(0.46, 0.775, "Poids sollicités par token", fontsize=12, weight="bold")
fig.text(0.46, 0.665, "7B actifs sur 95B = 7,4 % des poids par token",
         fontsize=10, color=TXT2)
# nuage actifs vs totaux
ax = fig.add_axes([0.5, 0.13, 0.46, 0.45]); style(ax); ax.grid(axis="y", color=GRID, lw=0.8)
ax.set_xscale("log"); ax.set_yscale("log")
for n, tot, act, src in PARAMS:
    is5 = n.startswith("Mistral 5")
    ax.scatter(tot, act, s=150 if is5 else 70, color=ACCENT if is5 else NEUTRAL, edgecolor=BG, linewidth=2, zorder=3)
    off = {"Mistral 5 Flash": (-10, 8, "right"), "MiniMax-M3.1-Flash": (9, 0, "left"), "GLM-5.3-Flash": (9, -10, "left"), "MiMo-V2.6-Flash": (9, -10, "left"),
           "Mistral 5 Nano": (-12, 8, "right"), "Mistral Small 4": (-2, -18, "center"),
           "Qwen3.8-Flash-Next": (9, -3, "left")}
    dx, dy, ha = off.get(n, (9, -4, "left"))
    ax.annotate(n, (tot, act), xytext=(dx, dy), textcoords="offset points", fontsize=9.5 if not is5 else 10.5,
                color=TXT if is5 else TXT2, weight="bold" if is5 else "normal", ha=ha)
ax.set_xlim(25, 2500); ax.set_ylim(2, 90)
ax.set_xlabel("Paramètres totaux (milliards, échelle log)", fontsize=10)
ax.set_ylabel("Paramètres actifs (B, log)", fontsize=10)
from matplotlib.ticker import FuncFormatter
fmt = FuncFormatter(lambda v, _: f"{v:g}")
from matplotlib.ticker import NullFormatter
ax.set_xticks([30, 100, 300, 1000]); ax.set_yticks([3, 5, 10, 20, 50])
ax.xaxis.set_major_formatter(fmt); ax.yaxis.set_major_formatter(fmt)
ax.xaxis.set_minor_formatter(NullFormatter()); ax.yaxis.set_minor_formatter(NullFormatter())
ax.tick_params(which="minor", length=0)
fig.savefig("figures/05_architecture.png", facecolor=BG); plt.close(fig)
print("ok 04 05")
