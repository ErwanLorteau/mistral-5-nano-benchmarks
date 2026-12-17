#!/usr/bin/env bash
# Usage: ./pipeline.sh [profiles...]   (default: nano-low nano-high nano-max)
# Requirements: OpenRouter key in ~/.config/openrouter.key, Docker (LiveCodeBench sandbox).
set -euo pipefail
cd "$(dirname "$0")"
PROFILES=${*:-"nano-low nano-high nano-max"}
[ -d .venv ] || { uv venv -q -p 3.12 .venv && uv pip install -q -p .venv -r requirements.txt; }
[ -f data/aime2026.parquet ] || ./download_data.sh
for P in $PROFILES; do
  for b in aime2026 gpqa mmlupro ifeval lcb; do
    R=""; [ "$b" = aime2026 ] && R="--repeats 4"
    .venv/bin/python harness/run.py "$P" "$b" $R --conc 32 &
  done
done
wait
for P in $PROFILES; do
  .venv/bin/python harness/ifeval_eval.py "$P"
  .venv/bin/python harness/lcb_eval.py "$P"
done
.venv/bin/python harness/summarize.py
.venv/bin/python harness/infographic.py
