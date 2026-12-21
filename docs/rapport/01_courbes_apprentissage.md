# Courbes d'apprentissage des modèles Transformer

**Statut** : lecture seule des valeurs enregistrées dans MLflow **pendant** les entraînements du
2026-11-23. Rien n'a été réentraîné ni recalculé.
**Script** : `evaluation/rapport_courbes.py` (ouvre `mlflow.db` en lecture seule).
**Fichiers** : `01_courbes_apprentissage.csv` et les images locales `images/01_*.png` (non commitées).

## Ce qui a été enregistré

| Modèle | Run MLflow | Gel (D-031) | Perte d'entraînement par époque | Métrique de validation par époque |
|---|---|---|---|---|
| F2 CUAD, poids atténué (racine, ≈ 10) | `46221b6d…` | **retenu** (durée, responsabilité) | oui (3 époques) | oui : macro-F1, validation CUAD |
| F2 CUAD, poids = négatifs / positifs (≈ 100) | `f1063017…` | écarté | oui (3 époques) | oui : macro-F1, validation CUAD |
| F2 confidentialité | `0e5cdf5e…` | **retenu** | oui (3 époques) | oui : macro-F1 (= F1, une seule famille), dev ContractNLI |
| F4 NLI (paires) | `3a33b7d1…` | **retenu** | oui (2 époques) | **non enregistrée** : le script n'évalue le dev qu'après la dernière époque |

La résiliation de F2 utilise TF-IDF + régression logistique (pas de Transformer) : il n'y a donc
pas de courbe par époque pour elle.

## Valeurs par époque

| Modèle | Époque | Perte d'entraînement | Macro-F1 de validation |
|---|---|---|---|
| F2 CUAD, poids racine (retenu) | 1 | 0,1174 | 0,5104 |
| | 2 | 0,0712 | 0,6145 |
| | 3 | 0,0505 | **0,6250** |
| F2 CUAD, poids rapport (écarté) | 1 | 0,5416 | 0,3850 |
| | 2 | 0,3240 | 0,5008 |
| | 3 | 0,2411 | **0,5064** |
| F2 confidentialité (retenu) | 1 | 0,4192 | 0,8509 |
| | 2 | 0,2518 | 0,8454 |
| | 3 | 0,1761 | **0,8622** |
| F4 NLI (retenu) | 1 | 0,4750 | non enregistré |
| | 2 | 0,2471 | non enregistré (macro-F1 dev après l'époque 2 : 0,7167) |

## Critère de choix de la meilleure époque

- **F2 (CUAD et confidentialité)** : `training/transformer_extraction.py` évalue le modèle sur la validation
  après **chaque** époque. Pour chaque famille, il choisit le seuil qui maximise le F1, puis il garde
  l'époque au **meilleur macro-F1** (paramètre MLflow `meilleure_epoque`). Les trois modèles F2 ont gardé
  l'**époque 3**, la dernière. Le nombre d'époques (3) a été fixé **avant** l'entraînement (D-012).
- **F4 NLI** : `training/nli_contractnli.py` n'a **pas** de choix d'époque. Le nombre d'époques (2) est
  fixé avant l'entraînement, et le modèle de la **dernière époque** est gardé. Le dev sert seulement à
  régler les deux seuils (document 0,85 ; évidence 0,95).

## Comment les lire

1. **Toutes les pertes baissent** d'une époque à l'autre : les modèles apprennent sans diverger.
2. **Les pertes des deux modèles F2 CUAD ne se comparent pas** entre elles : le poids donné aux exemples
   positifs change la formule de la perte (≈ 100 contre ≈ 10). Seuls les macro-F1 de validation se comparent.
3. **Le macro-F1 de F2 CUAD monte encore à l'époque 3** (+0,011 entre les époques 2 et 3 pour le modèle
   retenu). Une 4e époque aurait peut-être aidé, mais elle n'a pas été essayée : ce serait une limite à
   mentionner (déjà notée dans `docs/analyses/transformer_f2_val.md`).
4. **La confidentialité baisse légèrement à l'époque 2** (0,851 → 0,845) puis remonte (0,862). Sur 2 872
   segments du dev, un écart de 0,006 reste faible.
5. **Les macro-F1 par époque sont optimistes** : les seuils sont choisis sur la même validation qui sert
   à les mesurer. Les seuils figés plus tard (D-031) ne sont pas ceux de l'entraînement (par exemple durée
   0,27 au lieu de 0,85). Les F1 de validation au seuil figé sont dans `02_matrices_confusion.csv`.
6. **Pas de sur-apprentissage visible**, mais avec seulement 2 ou 3 points par courbe, on ne peut pas
   conclure plus loin.
