# Mistral 5 Nano : benchmarks indépendants

> ⚠️ **Résultats provisoires** (17 déc. 2026) : quelques requêtes `high`/`max` (LiveCodeBench, GPQA) sont encore en cours. Le tableau sera mis à jour.

Évaluation indépendante de **Mistral 5 Nano** (`mistralai/mistral-5-nano`, sorti le 17 décembre 2026) via OpenRouter, sur une suite de benchmarks publics et reproductibles, aux trois niveaux d'effort de raisonnement (`low`, `high`, `max`).

![Résumé](figures/00_hero.png)

## Résultats

<!-- RESULTS_TABLE -->
| Benchmark | Mistral 5 Nano (low) | Mistral 5 Nano (high) | Mistral 5 Nano (max) |
|---|---:|---:|---:|
| AIME 2026 | **96.7** <sub>±3.5</sub> | **97.5** <sub>±3.1</sub> | **100.0** <sub>±1.6</sub> |
| GPQA Diamond | **83.8** <sub>±5.1</sub> | **91.8** <sub>±3.9</sub> | **93.3** <sub>±3.6</sub> |
| MMLU-Pro (350) | **84.0** <sub>±3.8</sub> | **84.3** <sub>±3.8</sub> | **87.4** <sub>±3.5</sub> |
| IFEval (strict prompt) | **89.1** <sub>±2.6</sub> | **92.8** <sub>±2.2</sub> | **94.8** <sub>±1.9</sub> |
| LiveCodeBench v6 | **88.7** <sub>±4.8</sub> | **93.5** <sub>±3.8</sub> | **94.5** <sub>±3.6</sub> |
| Moyenne (5 benchs) | 88.5 | 92.0 | 94.0 |
| Coût total (USD) | 0.45 | 0.88 | 1.71 |
| Débit médian (tok/s) | 292 | 318 | 356 |
| Tokens de sortie moyens / requête | 3 031 | 6 052 | 12 136 |
<!-- /RESULTS_TABLE -->

Les valeurs `±` sont les demi-largeurs de l'intervalle de confiance à 95 % (Wilson).

![Scores par effort](figures/01_scores_par_effort.png)
![Coût vs score](figures/02_cout_vs_score.png)
![GPQA comparaison](figures/04_gpqa_comparaison.png)
![Architecture](figures/05_architecture.png)

## Contexte : Artificial Analysis Intelligence Index

Mistral 5 Nano n'est pas encore évalué par Artificial Analysis. Pour situer le modèle, voici les scores publiés pour les modèles de sa catégorie de prix et pour la gamme Mistral. **Ces chiffres ne sont pas comparables directement à nos mesures** : l'Index v5 repose sur des tâches agentiques privées (AA-Briefcase, FrontierCode, Terminal-Bench…), alors que notre suite utilise des benchmarks publics à réponse unique.

![AA Index](figures/03_aa_index_contexte.png)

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
