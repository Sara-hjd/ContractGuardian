# Évaluation finale — jeu « val » (D-033)

*Généré le 2026-11-30T02:48:55 UTC par `evaluation/evaluation_finale.py` ; modèles : D-031 (déclaré le 2026-11-30) ; signature : sans objet (validation).*

## F2 — CUAD (3 familles)

| Système | Famille | Précision | Rappel | F1 | Rappel par annotation |
|---|---|---|---|---|---|
| retenu (D-012) | durée | 0.500 | 0.863 | 0.633 (IC95 0.580–0.693) | 0.909 |
| retenu (D-012) | résiliation | 0.500 | 0.521 | 0.510 (IC95 0.390–0.598) | 0.640 |
| retenu (D-012) | responsabilité | 0.503 | 0.762 | 0.606 (IC95 0.504–0.688) | 0.879 |
| retenu (D-012) | macro | 0.501 | 0.716 | 0.583 | 0.809 |
| TF-IDF | durée | 0.502 | 0.806 | 0.619 | 0.870 |
| TF-IDF | résiliation | 0.500 | 0.521 | 0.510 | 0.640 |
| TF-IDF | responsabilité | 0.503 | 0.713 | 0.590 | 0.871 |
| TF-IDF | macro | 0.502 | 0.680 | 0.573 | 0.794 |
| BM25 | durée | 0.667 | 0.115 | 0.196 | 0.197 |
| BM25 | résiliation | 0.209 | 0.415 | 0.278 | 0.517 |
| BM25 | responsabilité | 0.250 | 0.327 | 0.283 | 0.474 |
| BM25 | macro | 0.375 | 0.286 | 0.252 | 0.396 |
| mots-clés | durée | 0.093 | 0.698 | 0.164 | 0.750 |
| mots-clés | résiliation | 0.206 | 0.479 | 0.288 | 0.562 |
| mots-clés | responsabilité | 0.157 | 0.594 | 0.248 | 0.784 |
| mots-clés | macro | 0.152 | 0.590 | 0.234 | 0.699 |

## F2 confidentialité — ContractNLI (dev)

| Système | Précision | Rappel | F1 | Rappel par évidence |
|---|---|---|---|---|
| retenu (seuil 0,95) | 0.852 | 0.873 | 0.862 | 0.920 |
| mots-clés | 0.433 | 0.877 | 0.580 | 0.909 |

## F4 — NLI (dev, 1037 couples)

- Macro-F1 : **0.717** (IC95 0.683–0.750) ; exactitude 0.778
- Évidences : précision 0.678, rappel 0.588, F1 0.630

## Calibration (certitudes affichées, mesure seulement)

| Score | ECE | Brier |
|---|---|---|
| F2 durée | 0.0024 | 0.0050 |
| F2 résiliation | 0.0014 | 0.0052 |
| F2 responsabilité | 0.0026 | 0.0045 |
| F2 confidentialité | 0.0126 | 0.0415 |
| F4 NLI (document) | 0.0505 | 0.1406 |

## F5 — recherche (809 questions avec réponse, 61 contrats)

| Recherche | rappel@1 | rappel@3 | rappel@5 | rappel@10 | MRR |
|---|---|---|---|---|---|
| mots : texte intégral PostgreSQL (ts_rank_cd) | 0.208 | 0.417 | 0.518 | 0.638 | 0.334 |
| mots : BM25 | 0.347 | 0.519 | 0.585 | 0.672 | 0.447 |
| sens : embeddings (bge-small) | 0.313 | 0.468 | 0.543 | 0.642 | 0.411 |
| hybride : PostgreSQL + embeddings (actuel) | 0.323 | 0.503 | 0.586 | 0.682 | 0.433 |
| hybride : BM25 + embeddings | 0.368 | 0.532 | 0.602 | 0.696 | 0.469 |

## F5 — réponses (200 questions, graine 0 ; 70 avec réponse)

| Système | Exactitude équilibrée | Bonnes réponses | Bonnes abstentions | Réponses fausses / données | Taux de réponse |
|---|---|---|---|---|---|
| extractif (seuil 0,71) | 0.480 | 0.129 | 0.831 | 0.780 | 0.205 |
| RAG + vérification NLI 0,85 | 0.560 (IC95 0.503–0.624) | 0.243 | 0.877 | 0.575 | 0.200 |

- Fidélité automatique (éléments critiques retrouvés dans les passages cités) : 1.000 ; temps moyen 4.6 s
