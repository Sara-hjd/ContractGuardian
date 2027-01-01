# 10. Robustesse rédactionnelle de F5 (cahier PFA-13)

**Statut** : **préparé, mesure en attente.** Les variantes des questions sont des annotations humaines :
elles sont écrites par **Sara et Ilyas**, jamais générées automatiquement (règle 3 et règle de travail du
projet). La mesure sera lancée quand le fichier des variantes sera rempli et relu.

**Règles** : validation seulement (le test reste fermé, D-033) ; modèles gelés (D-031, contrôle
automatique au début du script) ; calcul **descriptif, après coup**, étiqueté D-037 ; **aucun réglage** ne
sera tiré de ces chiffres (ni seuil, ni top-k, ni poids de l'hybride).

## Question posée

Si on pose la même question avec d'autres mots, ou dans un autre ordre, sans changer le sens, est-ce que :
1. la recherche hybride (BM25 + embeddings, recherche par défaut depuis D-024) retrouve toujours le bon passage dans ses
   5 premiers résultats (**Rappel@5**) ?
2. le RAG s'abstient-il plus ou moins souvent (**taux d'abstention**) ?

## Protocole

| Étape | Détail |
|---|---|
| Questions | 30 questions F5 de **validation** qui ont une réponse dans le contrat, **une par catégorie CUAD** (30 catégories différentes), tirage avec la graine 0 |
| Formulation d'origine | la requête utilisée partout dans F5 : « catégorie. description de la catégorie » (question CUAD) |
| Variante 1 : synonymes | mêmes idées, autres mots (ex. *termination* → *ending*) |
| Variante 2 : ordre des mots | mêmes mots autant que possible, phrase réorganisée |
| Règle commune | le sens ne change pas ; pas de mot pris dans le contrat ; relecture croisée Sara / Ilyas |
| Recherche | `rechercher(..., k=10, mode="hybride_bm25")`, le mode par défaut de l'application |
| RAG | le même graphe que l'application (5 passages, LLM local, vérification NLI au seuil figé de D-025) |
| Mesures | Rappel@1, **Rappel@5**, MRR ; **taux d'abstention** du RAG ; part de réponses qui citent le bon passage ; stabilité entre l'originale et chaque variante |

Le guide d'écriture est `docs/annotation/GUIDE_F5_ROBUSTESSE.md` (R01–R15 : Sara ; R16–R30 : Ilyas).

## Fichiers

| Fichier | Contenu | Commité ? |
|---|---|---|
| `data/annotations/f5_robustesse/variantes_v1.csv` | identifiant R01–R30, titre CUAD, catégorie, les 2 variantes, auteur, date | oui (exception D-003 : annotations, aucun texte de contrat) |
| `data/processed/robustesse_originales.csv` | les 30 formulations d'origine, pour écrire les variantes | non (local) |
| `docs/rapport/10_robustesse.csv` | une ligne par formulation : rang du bon passage, top-5, abstention, raison, durée | oui, après la mesure |
| `docs/rapport/10_robustesse_resume.csv` | une ligne par forme (originale, synonymes, ordre) : agrégats et statut D-037 | oui, après la mesure |

## Commandes

```bash
# 1. Déjà fait le 2027-01-01 : tirage des 30 questions et modèle vide à remplir
PYTHONPATH=src .venv/bin/python -u evaluation/robustesse_preparer.py

# 2. Après l'écriture des variantes : contrôle du format (aucune variante > 300 caractères, colonnes)
.venv/bin/python -m pytest tests/test_annotations.py -q

# 3. Mesure (base cg-postgres et Ollama lancés ; ≈ 90 appels au LLM)
PYTHONPATH=src:evaluation .venv/bin/python -u evaluation/rapport_robustesse.py
```

Le script refuse de tourner si une variante manque, si une question n'est pas de validation, ou si un
modèle n'est plus conforme au gel.

## Résultats

*À remplir après la mesure* (tableau originale / synonymes / ordre : Rappel@5, MRR, taux d'abstention,
bonnes réponses ; puis stabilité). 30 questions, c'est peu : une question qui change de résultat fait varier
le Rappel@5 de 3,3 points. Les écarts seront donc lus comme des **indices**, pas comme des preuves.
