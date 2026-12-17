# Mistral 5 Nano : benchmarks indépendants

> ⚠️ **Résultats provisoires** (17 déc. 2026) : quelques requêtes `high`/`max` (LiveCodeBench, GPQA) sont encore en cours. Le tableau sera mis à jour.

Évaluation indépendante de **Mistral 5 Nano** (`mistralai/mistral-5-nano`, poids ouverts, sorti le 17 décembre 2026) via OpenRouter, sur une suite de benchmarks publics et reproductibles, aux trois niveaux d'effort de raisonnement (`low`, `high`, `max`).

![Résumé](figures/00_hero.png)

## Résultats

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

Les valeurs `±` sont les demi-largeurs de l'intervalle de confiance à 95 % (Wilson).

![Scores par effort](figures/01_scores_par_effort.png)
![Coût vs score](figures/02_cout_vs_score.png)

## Face à sa catégorie : GPQA Diamond

GPQA Diamond est le seul benchmark de notre suite pour lequel il existe des mesures **tierces** récentes sur les concurrents (Epoch AI, Artificial Analysis). En effort `max`, Nano obtient le meilleur score du panel, à égalité statistique avec DeepSeek V4.1 Flash et Qwen3.8-Flash-Next.

![GPQA comparaison](figures/04_gpqa_comparaison.png)

Toutes les valeurs collectées, y compris celles annoncées par les labos, se trouvent dans [`reference/published_scores.json`](reference/published_scores.json), avec l'URL de chaque chiffre.

## Architecture

Les poids sont publiés sur Hugging Face sous le nom [`mistralai/NemoChonk-Nano-95B-A7B-Preview`](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview), sous la licence « Mistral 5 Ecosystem Open-Weight License » (MIT modifiée). La figure ci-dessous est construite à partir de son `params.json`, copié dans [`reference/nano_params.json`](reference/nano_params.json).

- **Taille** : 95,2B paramètres au total, dont 6,7B actifs par token. Le modèle tient sur un seul H100 ou H200 (experts en MXFP4, reste en FP8).
- **Couches** : 72 sous-couches hybrides, soit 32 couches GDP (attention linéaire Gated DeltaProduct), 8 couches d'attention complète clairsemée (DSA top-2048, MQA à 1 tête KV, sans RoPE), 28 couches MoE et 4 MLP denses.
- **MoE** : 512 experts routés (top-10) plus 1 expert partagé, avec un espace latent d'experts de dimension 768 (« shortcut MoE ») et une activation squared ReLU.
- **Prédiction** : multi-token (MTP), 3 tokens d'avance. Contexte de 1M tokens, cache KV en FP8, vocabulaire de 262k tokens.
- **Vision** : encodeur de 30 couches (patchs de 14 px, images jusqu'à 1540 px).
- **Entraînement** : 21T tokens, optimiseur Muon, pré-entraînement conjoint avec NVIDIA (Megatron).

![Architecture](figures/05_architecture.png)
![Paramètres actifs vs totaux](figures/06_params_actifs_totaux.png)

## Contexte : Artificial Analysis Intelligence Index

Artificial Analysis n'a pas encore publié Mistral 5 Nano sur son site. Selon la carte du modèle, Mistral annonce un **Intelligence Index v5.0.2 de 35,7** en effort Max. Ce chiffre est auto-déclaré : Mistral indique que l'évaluation a été faite par AA. Il placerait Nano au-dessus de tous les modèles de sa gamme de prix, à l'exception de Claude Haiku 5.5 (37).

**Ces chiffres ne sont pas comparables directement à nos mesures** : l'Index v5 repose sur des tâches agentiques privées (AA-Briefcase, FrontierCode, Terminal-Bench…), alors que notre suite utilise des benchmarks publics à réponse unique.

![AA Index](figures/03_aa_index_contexte.png)
![AA détail](figures/07_aa_detail_carte_mistral.png)

Données brutes : [`reference/aa_index.json`](reference/aa_index.json), avec la source de chaque valeur.

## Protocole

| Benchmark | Taille | Métrique | Source des données |
|---|---|---|---|
| AIME 2026 | 30 problèmes × 4 tirages | pass@1 moyen, réponse dans `\boxed{}` | [MathArena/aime_2026](https://huggingface.co/datasets/MathArena/aime_2026) |
| GPQA Diamond | 198 questions | exactitude QCM, choix mélangés avec une graine fixe | [idavidrein/gpqa](https://github.com/idavidrein/gpqa) |
| MMLU-Pro | 350 questions (25 par catégorie × 14, graine 1234) | exactitude QCM 10 choix | [TIGER-Lab/MMLU-Pro](https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro) |
| IFEval | 541 prompts | prompt-level strict (lib officielle) | [google/IFEval](https://huggingface.co/datasets/google/IFEval) + [google-research](https://github.com/google-research/google-research/tree/master/instruction_following_eval) |
| LiveCodeBench v6 | 175 problèmes (janv.–avr. 2025) | pass@1, tests publics et privés | [livecodebench/code_generation_lite](https://huggingface.co/datasets/livecodebench/code_generation_lite) |

- **API** : OpenRouter, fournisseur unique (Mistral). Paramètre `reasoning.effort` à `low` / `high` / `max`. Le modèle n'accepte pas de température, que l'effort de raisonnement fixe lui-même : on garde donc les valeurs par défaut.
- **Tokens de sortie max** : 131 072 (`high`, `max`) et 65 536 (`low`).
- **Prompts QCM** : format Artificial Analysis (`Answer: X` sur la dernière ligne). L'extraction utilise la regex AA, avec repli sur `\boxed{}` et « answer is ».
- **Code** : le code généré est exécuté dans un conteneur Docker sans réseau, en lecture seule (`python:3.12-slim`), avec 10 s par test.
- **Erreurs** : les requêtes en échec (réseau, 5xx) sont rejouées jusqu'à obtenir une réponse. Aucune question n'est exclue du score.
- **Débit** : médiane de `tokens de sortie / latence` sur les requêtes de plus de 500 tokens, mesurée **sous charge** (environ 32 requêtes en parallèle). Une mesure de latence isolée (TTFT, débit en flux) est prévue séparément.

## Limites à garder en tête

- **Contamination possible** : AIME 2026 (février 2026) et LiveCodeBench v6 (début 2025) sont antérieurs à la sortie du modèle. Des scores proches de 100 % sur ces benchmarks sont à lire avec prudence.
- **MMLU-Pro** est un sous-échantillon de 350 questions, d'où des intervalles de confiance plus larges que sur l'ensemble complet.
- **IFEval et MMLU-Pro** approchent de la saturation pour les modèles récents.
- **Fournisseur** : un seul fournisseur, mesuré le jour de la sortie. Les performances peuvent évoluer.

## Reproduire

```bash
# Clé OpenRouter dans ~/.config/openrouter.key ; Docker requis pour LiveCodeBench
./pipeline.sh                 # nano-low nano-high nano-max
DOCKER="sudo docker" ./pipeline.sh nano-max   # si l'utilisateur n'est pas dans le groupe docker
```

Résultats bruts par requête dans `results/<profil>/<bench>.jsonl` (réponse, raisonnement, tokens, coût, latence). Les réponses GPQA ne sont pas publiées, conformément à la demande des auteurs du benchmark.
