# Éléments pour le rapport

Ce dossier rassemble les éléments produits le 2026-12-21 à partir du dépôt pour compléter le rapport du
PFA. Le rapport lui-même est rédigé ailleurs.

**Règles respectées** :
- le jeu de test n'est **jamais** rouvert (D-033) ; seuls des chiffres déjà enregistrés sur le test sont cités ;
- les calculs faits après coup sont **descriptifs** et signalés comme tels (D-037) ;
- aucun modèle, seuil ou fichier de résultats n'a changé (`tests/test_gel.py` au vert) ;
- aucun texte de contrat n'est commité.

**Images** : elles sont gardées en local dans `images/`, qui est ignoré par Git. Les scripts les régénèrent.
Seuls les fichiers `.md` et `.csv` sont commités.

| N° | Fichier | Contenu | Script |
|---|---|---|---|
| 1 | `01_courbes_apprentissage.md`, `.csv` | Perte et macro-F1 de validation par époque (MLflow), critère de la meilleure époque | `evaluation/rapport_courbes.py` |
| 2 | `02_matrices_confusion.md`, `.csv`, `02_f4_confusion_dev.csv` | Matrices de confusion et PR-AUC de F2 (validation, seuils figés) ; matrice 3 × 3 de F4 (dev) | `evaluation/rapport_matrices.py` |
| 3 | `03_reglages.md`, `.csv`, `03_seuil_abstention_train.csv` | Segmentation, fusion, top-k, BM25 / dense / hybride, poids des positifs, seuil d'abstention | `evaluation/rapport_reglages.py` |
| 4 | `04_ressources.md`, `.csv` | Disque, paramètres, mémoire pendant une question, durées d'entraînement | `evaluation/rapport_ressources.py` |
| 5 | `05_captures.md` | Liste des captures (export JSON et PDF, V1/V2, hypothèse, utilisateurs) | `frontend/e2e/captures_rapport.mjs` |
| 6 | `06a_registre_decisions.md`, `06b_dictionnaire_donnees.md`, `06c_installation_demonstration.md` | Annexes : décisions D-001 à D-037, dictionnaire des données, installation et démonstration | — |
| 7 | `07_resultats_publies.md` | Chiffres publiés par CUAD (Hendrycks et al., 2021) et ContractNLI (Koreeda et Manning, 2021), avec table et page | — |
| 8 | `08_risques_et_taches.md` | Registre des risques avec un responsable (proposé, à confirmer) et tableau des tâches avec leurs durées | — |
| 9 | `09_longueur_clauses.md`, `.csv` | Longueur des clauses CUAD annotées (caractères, tokens) par famille et catégorie, train + validation ; part > 256 tokens (ajout du 2027-01-01, cahier PFA-13) | `evaluation/rapport_longueur_clauses.py` |
| 10 | `10_robustesse.md` | Robustesse rédactionnelle de F5 sur 30 questions de validation : protocole prêt, **mesure en attente** des variantes écrites par Sara et Ilyas (ajout du 2027-01-01, cahier PFA-13) | `evaluation/robustesse_preparer.py`, `evaluation/rapport_robustesse.py` |

## Relancer les scripts (depuis la racine, avec le `.venv`)

```bash
.venv/bin/python evaluation/rapport_courbes.py
PYTHONPATH=src:evaluation .venv/bin/python -u evaluation/rapport_matrices.py      # ≈ 10 min (modèles sur la validation)
PYTHONPATH=src:evaluation .venv/bin/python evaluation/rapport_reglages.py
PYTHONPATH=src .venv/bin/python evaluation/rapport_ressources.py                 # API, base et Ollama lancés
PYTHONPATH=src .venv/bin/python evaluation/rapport_longueur_clauses.py           # ≈ 1 min
PYTHONPATH=src:evaluation .venv/bin/python -u evaluation/rapport_robustesse.py   # après l'écriture des variantes
```
