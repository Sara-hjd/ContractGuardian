# F2 : baseline BM25 et calibration des scores (séance 3) — validation

*2026-11-30. Validation CUAD (61 contrats, 11 465 segments PDF) et dev de ContractNLI. Méthodes écrites
avant le calcul (D-029, D-030). Test fermé. Scripts : `evaluation/baseline_bm25_f2.py`,
`evaluation/calibration_f2_nli.py`.*

## Baseline BM25 de F2 (D-029), critère de D-012 (rappel par annotation sous précision ≥ 0,50)

| Famille (annotations) | Mots-clés : rappel annot. (précision) | **BM25** : seuil, rappel annot. (précision) | TF-IDF (D-012) | Transformer atténué (D-012) |
|---|---|---|---|---|
| durée (208) | 0,750 (0,093) | 10,9 ; **0,197** (0,667) | 0,870 | **0,909** |
| résiliation (89) | 0,562 (0,206) | **non admissible** (précision max 0,333) | **0,640** | 0,438 |
| responsabilité (116) | 0,784 (0,157) | **non admissible** (précision max 0,455) | 0,871 | **0,879** |

- **Mots-clés** : beaucoup de clauses trouvées, mais **précision très faible** (9 à 21 %) : non admissible
  sous le critère (rapporté sans seuil, comme dans D-006).
- **BM25** : avec des requêtes génériques (« catégorie. description »), il ne sépare pas assez les
  clauses du reste du contrat : précision 0,50 atteinte seulement en durée, avec 19,7 % des clauses.
  Meilleur F1 par segment : 0,283 (durée), 0,278 (résiliation), 0,283 (responsabilité).
- **Lecture** : retrouver le **bon passage pour une question** (F5, où BM25 est le meilleur classement par
  mots) et **décider si un segment est une clause** (F2) sont deux tâches différentes ; pour la seconde,
  un modèle **appris** (TF-IDF, Transformer) fait bien mieux qu'un classement par mots sans apprentissage.

## Calibration (D-030) : Platt, 2 plis par contrat, mesures sur données non vues

| Score | Exemples (positifs) | ECE brut → calibré | Brier brut → calibré |
|---|---|---|---|
| F2 durée (Transformer) | 11 465 (139) | 0,0074 → 0,0024 | 0,0076 → 0,0050 |
| F2 résiliation (TF-IDF) | 11 465 (94) | 0,0083 → 0,0012 | 0,0068 → 0,0053 |
| F2 responsabilité (Transformer) | 11 465 (101) | 0,0057 → 0,0017 | 0,0069 → 0,0045 |
| F2 confidentialité (Transformer, dev ContractNLI) | 2 872 (527) | 0,078 → 0,013 | 0,068 → 0,042 |
| **F4 NLI, décision au niveau du document** (dev) | 689 (522 justes) | **0,213 → 0,049** | 0,218 → 0,142 |

![Diagrammes de fiabilité](calibration_validation.png)

- **Tous les scores bruts sont trop optimistes** (courbes bleues sous la diagonale). Exemple : un segment
  « responsabilité » au score brut 0,90 n'en relève vraiment que dans environ **30 %** des cas ; une
  décision NLI au score 0,95 est juste dans environ **53 %** des cas.
- Les cinq calibreurs réduisent l'ECE sur données non vues → **adoptés pour l'affichage** (règle de
  D-030) ; paramètres dans `models/calibration.json` (non commité ; valeurs dans D-030).
- **Limites** : pour F2, l'ECE par segment est petit parce que 99 % des segments sont négatifs et ont un
  score proche de 0 ; les intervalles hauts contiennent peu d'exemples (courbes bruitées). La certitude
  affichée est une **indication**, pas une garantie. Les alertes F3 ne sont pas calibrées (annotations
  humaines à venir).
