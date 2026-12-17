#!/usr/bin/env bash
# Downloads the datasets from their official sources.
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p data
git clone -q --depth 1 https://github.com/idavidrein/gpqa.git data/gpqa-repo
(cd data/gpqa-repo && unzip -q -P deserted-untie-orchid dataset.zip)   # public password, see the GPQA README
git clone -q --depth 1 --filter=blob:none --sparse https://github.com/google-research/google-research.git data/gr
(cd data/gr && git sparse-checkout set instruction_following_eval)
.venv/bin/python harness/download.py
.venv/bin/python -c "import nltk; nltk.download('punkt', quiet=True); nltk.download('punkt_tab', quiet=True)"
docker pull -q python:3.12-slim || sudo docker pull -q python:3.12-slim
