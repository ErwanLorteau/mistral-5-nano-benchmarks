# Mistral 5 Nano: independent benchmarks

Independent evaluation of **Mistral 5 Nano** (`mistralai/mistral-5-nano`, open weights, released December 17, 2026), run through OpenRouter on a suite of public, reproducible benchmarks at all three reasoning efforts (`low`, `high`, `max`).

![Summary](figures/00_summary.png)

## Results

<!-- RESULTS_TABLE -->
| Benchmark | Mistral 5 Nano (low) | Mistral 5 Nano (high) | Mistral 5 Nano (max) |
|---|---:|---:|---:|
| AIME 2026 | **96.7** <sub>±3.5</sub> | **97.5** <sub>±3.1</sub> | **100.0** <sub>±1.6</sub> |
| GPQA Diamond | **83.8** <sub>±5.1</sub> | **90.9** <sub>±4.0</sub> | **91.9** <sub>±3.8</sub> |
| MMLU-Pro (350) | **84.0** <sub>±3.8</sub> | **84.3** <sub>±3.8</sub> | **87.4** <sub>±3.5</sub> |
| IFEval (strict prompt) | **89.1** <sub>±2.6</sub> | **92.8** <sub>±2.2</sub> | **94.8** <sub>±1.9</sub> |
| LiveCodeBench v6 | **88.7** <sub>±4.8</sub> | **92.0** <sub>±4.1</sub> | **91.4** <sub>±4.2</sub> |
| Mean (5 benchmarks) | 88.5 | 91.5 | 93.1 |
| Total cost (USD) | 0.45 | 0.99 | 1.93 |
| Median throughput (tok/s) | 292 | 321 | 357 |
| Mean output tokens / request | 3,031 | 6,922 | 13,593 |
<!-- /RESULTS_TABLE -->

`±` is the half-width of the 95% confidence interval (Wilson). Every request in the suite is counted: requests that failed (network, 5xx) were retried until they returned an answer, and no question was dropped.

![Scores by effort](figures/01_scores_by_effort.png)
![Cost vs score](figures/02_cost_vs_score.png)

## Against its class: GPQA Diamond

GPQA Diamond is the only benchmark in our suite with recent **third-party** measurements of competing models (Epoch AI, Artificial Analysis). At `max` effort, Nano sits in the top group, within noise of DeepSeek V4.1 Flash and Qwen3.8-Flash-Next, and ahead of GPT-6 Luna, GLM-5.3-Flash, Claude Haiku 5.5 and every Qwen model at or under 35B.

![GPQA comparison](figures/04_gpqa_comparison.png)

Every value we collected, including lab-reported ones, is in [`reference/published_scores.json`](reference/published_scores.json) with the URL of each number.

## Architecture

The weights are published on Hugging Face as [`mistralai/NemoChonk-Nano-95B-A7B-Preview`](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview), under the "Mistral 5 Ecosystem Open-Weight License" (modified MIT). The figure below is built from the repository's `params.json`, which is copied into [`reference/nano_params.json`](reference/nano_params.json).

- **Size:** 95.2B total parameters, 6.7B active per token. The model fits on a single H100 or H200 (experts in MXFP4, everything else in FP8).
- **Layers:** 72 hybrid sublayers:
  - 32 GDP layers (Gated DeltaProduct linear attention)
  - 8 full sparse-attention layers (DSA top-2048, MQA with a single KV head, no RoPE)
  - 28 MoE layers
  - 4 dense MLP layers
- **MoE:** 512 routed experts (top-10) plus 1 shared expert, a 768-dim expert latent space ("shortcut MoE"), squared-ReLU activations.
- **Prediction and context:** multi-token prediction (MTP) 3 tokens ahead. 1M-token context with an FP8 KV cache and a 262k vocabulary.
- **Vision:** 30-layer encoder (14 px patches, images up to 1540 px).
- **Training:** 21T tokens with the Muon optimizer, pretrained jointly with NVIDIA (Megatron).

![Architecture](figures/05_architecture.png)
![Active vs total parameters](figures/06_active_vs_total_params.png)

## Context: Artificial Analysis Intelligence Index

Artificial Analysis has not yet published Mistral 5 Nano on its site. In the model card, Mistral reports an **Intelligence Index v5.0.2 of 35.7** at Max effort. The figure is self-reported, and Mistral says AA ran the evaluation. It would put Nano above every model in its price range except Claude Haiku 5.5 (37).

**These numbers are not directly comparable to ours.** Index v5 is built from private agentic tasks (AA-Briefcase, FrontierCode, Terminal-Bench…), while our suite uses public single-answer benchmarks.

![AA Index](figures/03_aa_index_context.png)
![AA breakdown](figures/07_aa_breakdown_mistral_card.png)

Raw data, with the source of each value: [`reference/aa_index.json`](reference/aa_index.json).

## Protocol

| Benchmark | Size | Metric | Data source |
|---|---|---|---|
| AIME 2026 | 30 problems × 4 samples | mean pass@1, answer in `\boxed{}` | [MathArena/aime_2026](https://huggingface.co/datasets/MathArena/aime_2026) |
| GPQA Diamond | 198 questions | MCQ accuracy, choices shuffled with a fixed seed | [idavidrein/gpqa](https://github.com/idavidrein/gpqa) |
| MMLU-Pro | 350 questions (25 per category × 14, seed 1234) | 10-choice MCQ accuracy | [TIGER-Lab/MMLU-Pro](https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro) |
| IFEval | 541 prompts | prompt-level strict (official library) | [google/IFEval](https://huggingface.co/datasets/google/IFEval) + [google-research](https://github.com/google-research/google-research/tree/master/instruction_following_eval) |
| LiveCodeBench v6 | 175 problems (Jan–Apr 2025) | pass@1, public + private tests | [livecodebench/code_generation_lite](https://huggingface.co/datasets/livecodebench/code_generation_lite) |

- **API:** OpenRouter, single provider (Mistral). `reasoning.effort` is set to `low`, `high` or `max`. The model does not accept a temperature, since the reasoning effort controls it, so defaults are used.
- **Max output tokens:** 131,072 for `high` and `max`, 65,536 for `low`.
- **MCQ prompts:** Artificial Analysis format (`Answer: X` on the last line). Answers are extracted with the AA regex, falling back to `\boxed{}` and "answer is".
- **Code:** generated programs run in a read-only Docker container with no network (`python:3.12-slim`), with a 10 s limit per test.
- **Throughput:** median of `output tokens / latency` over requests longer than 500 tokens, measured **under load** (about 32 parallel requests).

## Caveats

- **Possible contamination.** AIME 2026 (February 2026) and LiveCodeBench v6 (early 2025) predate the model, so scores near 100% should be read with care.
- **MMLU-Pro** is a 350-question subsample, so its confidence intervals are wider than on the full set.
- **IFEval and MMLU-Pro** are close to saturation for recent models.
- **Single provider,** measured on launch day. Performance may change.

## Reproduce

```bash
# OpenRouter key in ~/.config/openrouter.key; Docker is required for LiveCodeBench
./pipeline.sh                                  # nano-low nano-high nano-max
DOCKER="sudo docker" ./pipeline.sh nano-max    # if your user is not in the docker group
```

Per-request raw results are in `results/<profile>/<bench>.jsonl` (answer, reasoning, tokens, cost, latency). GPQA responses are not published, as the benchmark authors request.
