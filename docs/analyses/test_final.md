# Évaluation finale — jeu « test » (D-033)

*Généré le 2026-11-30T03:30:31 UTC par `evaluation/evaluation_finale.py` ; modèles : D-031 (déclaré le 2026-11-30) ; signature : Sara Hajdaoui (Sara-hjd), le 2026-11-30.*

## F2 — CUAD (3 familles)

| Système | Famille | Précision | Rappel | F1 | Rappel par annotation |
|---|---|---|---|---|---|
| retenu (D-012) | durée | 0.404 | 0.874 | 0.552 (IC95 0.490–0.626) | 0.927 |
| retenu (D-012) | résiliation | 0.341 | 0.530 | 0.415 (IC95 0.356–0.468) | 0.582 |
| retenu (D-012) | responsabilité | 0.443 | 0.780 | 0.565 (IC95 0.502–0.628) | 0.873 |
| retenu (D-012) | macro | 0.396 | 0.728 | 0.511 | 0.794 |
| TF-IDF | durée | 0.413 | 0.865 | 0.559 | 0.903 |
| TF-IDF | résiliation | 0.341 | 0.530 | 0.415 | 0.582 |
| TF-IDF | responsabilité | 0.421 | 0.706 | 0.527 | 0.836 |
| TF-IDF | macro | 0.392 | 0.700 | 0.500 | 0.774 |
| BM25 | durée | 0.607 | 0.159 | 0.252 | 0.233 |
| BM25 | résiliation | 0.110 | 0.339 | 0.166 | 0.369 |
| BM25 | responsabilité | 0.141 | 0.321 | 0.196 | 0.455 |
| BM25 | macro | 0.286 | 0.273 | 0.204 | 0.352 |
| mots-clés | durée | 0.096 | 0.766 | 0.170 | 0.813 |
| mots-clés | résiliation | 0.173 | 0.487 | 0.256 | 0.492 |
| mots-clés | responsabilité | 0.110 | 0.661 | 0.189 | 0.784 |
| mots-clés | macro | 0.126 | 0.638 | 0.205 | 0.696 |

## F2 confidentialité — ContractNLI (test)

| Système | Précision | Rappel | F1 | Rappel par évidence |
|---|---|---|---|---|
| retenu (seuil 0,95) | 0.861 | 0.818 | 0.839 | 0.887 |
| mots-clés | 0.424 | 0.818 | 0.558 | 0.885 |

## F4 — NLI (test, 2091 couples)

- Macro-F1 : **0.716** (IC95 0.693–0.738) ; exactitude 0.783
- Évidences : précision 0.684, rappel 0.578, F1 0.627

## Calibration (certitudes affichées, mesure seulement)

| Score | ECE | Brier |
|---|---|---|
| F2 durée | 0.0027 | 0.0054 |
| F2 résiliation | 0.0022 | 0.0048 |
| F2 responsabilité | 0.0023 | 0.0030 |
| F2 confidentialité | 0.0150 | 0.0457 |
| F4 NLI (document) | 0.0369 | 0.1454 |

## F5 — recherche (1233 questions avec réponse, 102 contrats)

| Recherche | rappel@1 | rappel@3 | rappel@5 | rappel@10 | MRR |
|---|---|---|---|---|---|
| mots : texte intégral PostgreSQL (ts_rank_cd) | 0.238 | 0.409 | 0.496 | 0.624 | 0.349 |
| mots : BM25 | 0.342 | 0.522 | 0.590 | 0.676 | 0.448 |
| sens : embeddings (bge-small) | 0.336 | 0.495 | 0.568 | 0.666 | 0.436 |
| hybride : PostgreSQL + embeddings (actuel) | 0.331 | 0.505 | 0.593 | 0.709 | 0.444 |
| hybride : BM25 + embeddings | 0.383 | 0.552 | 0.618 | 0.715 | 0.486 |

## F5 — réponses (200 questions, graine 0 ; 61 avec réponse)

| Système | Exactitude équilibrée | Bonnes réponses | Bonnes abstentions | Réponses fausses / données | Taux de réponse |
|---|---|---|---|---|---|
| extractif (seuil 0,71) | 0.505 | 0.082 | 0.928 | 0.737 | 0.095 |
| RAG + vérification NLI 0,85 | 0.607 (IC95 0.545–0.673) | 0.344 | 0.871 | 0.553 | 0.235 |

- Fidélité automatique (éléments critiques retrouvés dans les passages cités) : 0.957 ; temps moyen 4.2 s
