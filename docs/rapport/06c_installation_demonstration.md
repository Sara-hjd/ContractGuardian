# Annexe C — Guide d'installation et de démonstration

Ce guide reprend le `README.md` du dépôt (sections « Installation », « Interface » et « Démonstration »). Il
suppose une machine macOS. Toutes les commandes se lancent depuis la racine du projet.

## 1. Prérequis

Il faut Homebrew, Python 3.11, Git, Docker Desktop, Node.js 24 et Ollama. Les versions de référence sont
dans `docs/decisions.md` (D-031). Sur la machine de développement, `python3` est le Python 3.9 du système :
on passe toujours par l'environnement `.venv`.

## 2. Installation

```bash
python3.11 -m venv .venv && source .venv/bin/activate     # Python 3.11
python -m pip install -r requirements-lock.txt            # versions exactes (gel, D-031)
cp .env.example .env                                     # puis choisir un mot de passe de base
open -a Docker && docker compose up -d                   # PostgreSQL 17 + pgvector (db/init/)
python -m pytest                                         # tests (certains sont ignorés sans données ni modèles)
cd frontend && npm ci && cd ..                           # versions exactes de package-lock.json
ollama pull qwen3-vl:8b-instruct                         # LLM local (≈ 6 Go)
```

**Données** (non versionnées, voir `docs/data_provenance.md`) : CUAD v1 dans `data/raw/cuad/`, le
`data.zip` officiel dans `data/raw/cuad_official/`, ContractNLI dans `data/raw/contractnli/`.

**Préparation et modèles**, dans cet ordre, avec `PYTHONPATH=src` :

1. `cg.datasets.creer_splits`, `cg.datasets.preparer_segments`, `cg.datasets.preparer_segments_pdf`,
   `cg.datasets.preparer_segments_contractnli` ;
2. `training/transformer_extraction.py` (avec et sans `--poids-racine`),
   `training/sauvegarder_tfidf_resiliation.py`, `training/nli_contractnli.py` ;
3. `cg.recherche.indexer`, `cg.ingestion.completer_metadonnees`, `cg.explicatif.collecte`,
   `cg.explicatif.indexer` ;
4. `evaluation/calibration_f2_nli.py` (certitude affichée).

Vérification du gel : `python -c "from cg.gel import verifier_modeles; print(verifier_modeles())"` doit
afficher « conforme » pour les cinq modèles.

## 3. Comptes (une seule fois, D-036)

```bash
docker exec -i cg-postgres psql -U cg -d contractguardian < db/init/006_comptes.sql
PYTHONPATH=src python -m cg.comptes.creer_comptes secrets    # mots de passe tirés au hasard dans .env
PYTHONPATH=src python -m cg.comptes.creer_comptes admin      # premier administrateur
PYTHONPATH=src python -m cg.comptes.creer_comptes demo       # analyste, relecteur, admin.demo
PYTHONPATH=src python -m cg.comptes.creer_comptes attribuer analyste
```

Les mots de passe restent dans `.env`. Ils ne sont ni affichés ni commités.

## 4. Lancement

Il faut trois terminaux, avec `.venv` activé :

```bash
open -a Docker && docker compose up -d && open -a Ollama
PYTHONPATH=src python -m uvicorn cg.api.app:app --port 8000      # API : http://127.0.0.1:8000/docs
cd frontend && npm run dev                                       # interface (adresse affichée par Vite)
```

Contrôle : `curl -s localhost:8000/sante` doit afficher `"statut":"ok"`, le gel `D-031` et cinq modèles
« conforme ».

Contrôles du code de l'interface : `npm run lint && npm run build`, puis `npm run test:e2e` (tests Playwright).

## 5. Scénario de démonstration (≈ 10 minutes)

On utilise un contrat de **validation** CUAD ou un contrat public hors CUAD (corpus personnel, D-034),
**jamais** un contrat de test.

| Étape | Action dans l'interface | Ce qu'on montre |
|---|---|---|
| Importer | « Importer un contrat PDF » (≈ 10 s pour 6 à 9 pages) | Pages, segments, clauses détectées, 0 segment non traçable, pages sans texte signalées. |
| Clauses | Onglet « Clauses » | Les 4 familles ; score, certitude, section, page et positions ; boutons de revue. |
| Document | « voir dans le PDF » | Les clauses surlignées par famille, le passage cité encadré. |
| Question (extractif) | *What is the term of the agreement and when does it expire?* | Le passage cité, sa page et ses positions. |
| Question (LLM) | Même question, mode « Question sur le contrat » (≈ 5 s) | Une réponse vérifiée (citation mot pour mot + NLI) et sa trace. |
| Abstention | *Does the agreement include a liquidated damages clause?* | Le système s'abstient et donne la raison. |
| Expliquer un terme | *What is a liability cap?* | Une réponse tirée du corpus explicatif, avec l'attribution de la source. |
| Alertes | Onglet « Alertes (expérimental) » | Deux passages et le motif ; marquer « à vérifier ». |
| Hypothèse | *Some obligations of Agreement may survive termination of Agreement.* | Implique, contredit ou non mentionné, avec les évidences. |
| Comparer | Importer une seconde version, onglet « Comparer V1/V2 » | Les passages ajoutés, supprimés et modifiés. |
| Exporter | « Exporter : PDF · JSON » | Le rapport : clauses, alertes, questions, statuts de revue, versions figées, limites. |
| Historique | Onglet « Historique » | Toutes les questions du contrat, chacune avec sa trace. |

## 6. Démonstration par rôle (D-036, ≈ 3 minutes chacun)

| Rôle | Parcours | Ce qu'on montre |
|---|---|---|
| Analyste | Ouvrir un contrat, marquer une clause « À vérifier », poser une question, exporter | Il ne voit que ses contrats ; « Vérifié » et « Rejeté » lui sont refusés. |
| Relecteur | Filtre « Équipe », passer la clause à « Vérifié », rejeter une alerte | Les contrats de l'équipe, et les décisions de revue tracées. |
| Administrateur | Fonctionnalités et métriques, registre du gel, utilisation, utilisateurs, journal | Les métriques F1 à F7, la conformité du gel et la gestion des comptes, sans accès aux contrats. |

## 7. Limites à annoncer

Les contrats doivent être en anglais, et l'outil vise le droit commercial général. Il ne donne **aucun avis
juridique**. Les pages scannées ne sont pas lues (pas d'OCR). Les alertes sont expérimentales et la
certitude affichée est indicative.
