# Guide de rédaction — 25 questions pour F5 (cahier des charges)

*Pour : Sara et Ilyas. **Version 3, 2027-01-01** : **10 questions sans réponse** sur les 25, comme le
demande le cahier PFA-13 (section 05 : « constituer 25 requêtes et 10 questions sans réponse »), avec
**9 questions sans réponse sur un contrat** au lieu d'« au moins 8 » ; décision **D-038, proposée**, à
confirmer par l'encadrant. Version 2 (2026-11-30) : ajout de 5 questions de définition pour le mode
« Expliquer un terme » (D-027) et d'une colonne `mode`. Aucune question n'a encore été écrite.*

## But

Évaluer la question-réponse (F5) sur des **questions écrites par des humains**, pas seulement sur
les 41 questions types de CUAD. Le système doit **citer exactement** la réponse, ou **s'abstenir**.

L'application a **deux modes** (D-027) :
- **« Question sur le contrat »** : le RAG ne lit que le contrat ;
- **« Expliquer un terme »** : le RAG ne lit que le **corpus explicatif** (18 sources ouvertes :
  Wikipédia, guides GOV.UK, FAR, OMPI ; liste dans `src/cg/explicatif/sources.py`) et répond avec
  l'attribution de la source et la mention « information générale, pas une lecture du contrat ».

## Ce qu'il faut produire

- **25 questions** au total, dont **exactement 10 sans réponse** (D-038, proposée) :
  - **20 questions sur un contrat** (`mode = contrat`) : **11 avec réponse** et **9 sans réponse** dans le
    contrat visé (le système doit s'abstenir) ;
  - **5 questions de définition** (`mode = explication`) sur des termes des quatre familles (par
    exemple « What is a liability cap? », « What does termination for convenience mean? ») :
    **4 avec réponse** dans le corpus explicatif et **1 sans réponse** (un terme absent du corpus, pour
    vérifier que le système s'abstient).

| | Avec réponse | Sans réponse | Total |
|---|---|---|---|
| Questions sur un contrat | 11 | 9 | 20 |
| Questions de définition | 4 | 1 | 5 |
| **Total** | **15** | **10** | **25** |
- Questions sur un contrat : sur des contrats de **validation** CUAD déjà dans la base (liste : clé `"val"` de
  `data/splits/cuad_v1_splits.json`) — **jamais** des contrats de test.
- Varier : durée, résiliation, responsabilité, confidentialité, et d'autres sujets (paiement, droit
  applicable…). Varier aussi les contrats (au moins 8 contrats différents).
- Se répartir le travail (par exemple 13 / 12) ; chaque question a un seul auteur.

## Règles de rédaction

1. Écrire la question **en anglais**, **avec vos mots** : ne pas recopier une phrase du contrat
   (ce serait du texte de contrat dans le dépôt, et une question trop facile).
2. Une question = un seul point (« What is the notice period to terminate for convenience? »).
3. **Question sans réponse** : vérifier en lisant le contrat que la réponse n'y est vraiment pas
   (par exemple, demander une clause d'arbitrage dans un contrat qui n'en a pas).
4. **Question avec réponse** : repérer le passage qui répond, le **copier dans l'outil** ci-dessous
   (pas dans le fichier), et recopier dans le fichier la page et les positions qu'il renvoie.
5. **Question de définition** : la poser **sans** citer de contrat (« What is … ? ») ; chercher la
   réponse dans les sources du corpus explicatif ; avec réponse, donner la **clé de la source** dans
   `titre` (par exemple `wp-indemnity`) et les positions renvoyées par l'outil (`--source`) ; la page
   est vide pour une page web. Sans réponse : `titre` vide, `avec_reponse = non`.

```bash
docker compose up -d
PYTHONPATH=src .venv/bin/python -m cg.annotation.positions --titre "TITRE CUAD EXACT" --extrait "passage copié du contrat"
# → page=3 debut=12345 fin=12410
PYTHONPATH=src .venv/bin/python -m cg.annotation.positions --source wp-liquidated-damages --extrait "passage copié de la source"
# → page= debut=0 fin=74
```

Pour lire un contrat : `data/raw/cuad/CUAD_v1/full_contract_pdf/` (le PDF d'origine), ou exporter
son texte dans `data/processed/` (jamais commité).

## Format du fichier

Copier `data/annotations/f5_questions/MODELE_questions.csv` en `questions_v1.csv` (un seul fichier
pour vous deux) ; une ligne par question :

| Colonne | Contenu |
|---|---|
| `id_question` | `Q01` … `Q25` |
| `mode` | `contrat` (20 questions) ou `explication` (5 questions de définition) |
| `titre` | titre CUAD exact du contrat ; pour une définition : clé de la source explicative (vide sans réponse) |
| `question` | la question, en anglais, avec vos mots (300 caractères maximum) |
| `avec_reponse` | `oui` ou `non` |
| `page`, `debut`, `fin` | positions de la réponse (données par l'outil) ; vides si `avec_reponse = non` |
| `auteur` | identifiant GitHub |
| `date` | AAAA-MM-JJ |

Contrôle : `.venv/bin/python -m pytest tests/test_annotations.py`.
