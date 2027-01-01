# ContractGuardian

Outil d'aide à la lecture de **contrats commerciaux en anglais** : extraction des clauses clés
(durée, résiliation, responsabilité, confidentialité), détection prudente d'incohérences entre
clauses, et questions-réponses avec **citation exacte** du contrat ou **abstention**.

Projet de fin d'année (PFA), EMSI.

> ⚠️ **Avertissement** : ContractGuardian est un **outil d'aide à la lecture**.
> Il ne fournit **pas d'avis juridique** et ne remplace pas un professionnel du droit.
> Chaque résultat renvoie au passage exact du contrat pour être vérifié par un humain.

## Fonctionnalités

| ID | Fonctionnalité | Description | Statut |
|---|---|---|---|
| F1 | Ingestion PDF et provenance | Lire un contrat PDF et le découper en segments, chacun avec sa page et ses positions. | Fait (PyMuPDF par blocs ; page, positions, **section, statut d'extraction, rectangles** ; base PostgreSQL + pgvector ; OCR = extension non prévue) |
| F2 | Extraction de clauses | Repérer les clauses (durée, résiliation, responsabilité, confidentialité) : d'abord une baseline classique, puis un modèle Transformer. | Modèles figés (D-031) : baselines mots-clés, BM25 et TF-IDF, Transformer ; calibration ; **évalué sur le test** (2026-11-30, D-033) |
| F3 | Comparaison de paires de clauses | Comparer deux clauses pour signaler, avec prudence, une incohérence possible. | En cours (47 paires et grille prêtes, annotation par Sara et Ilyas ; règle d'alerte v1 figée) |
| F4 | NLI | Inférence en langage naturel (implication / contradiction / neutre), évaluée sur ContractNLI. | Modèle figé (D-031) : Transformer sur paires, dev ; calibré ; **évalué sur le test** (2026-11-30, D-033) |
| F5 | Recherche hybride et RAG avec abstention | Recherche par mots-clés + recherche vectorielle, puis réponse citant le texte exact, ou abstention. | En cours (vrai BM25 + embeddings ; seuil d'abstention réglé sur le train ; corpus explicatif de 18 sources indexé à part ; fidélité mesurée automatiquement, annotation humaine à faire) |
| F6 | Interface analyste | Interface web (React) pour importer un contrat, consulter les clauses et poser des questions. | Fait (import, clauses, **PDF surligné par famille**, questions en deux modes, alertes, hypothèse NLI, **revue « à vérifier »**, **export PDF/JSON**, **comparaison V1/V2**, limites affichées ; **sessions par rôle et tableau de bord administrateur**, D-036 ; **métriques par fonctionnalité selon le référentiel de l'encadrant**, D-037) |
| F7 | Traçabilité | Chaque sortie renvoie au segment source (page, positions) ; chaque expérience est suivie dans MLflow. | Fait (chaque réponse, alerte, hypothèse et comparaison enregistrée avec versions des modèles, paramètres, passages récupérés et statut de revue ; MLflow complet ; **compte de chaque exécution, revues tracées : qui, quand, ancien et nouveau statut**, D-036) |

## Architecture (prévue)

```
               ┌──────────────────────────┐
               │  Interface React (F6)    │
               └────────────┬─────────────┘
                            │ HTTP (JSON)
               ┌────────────▼─────────────┐
               │       API FastAPI        │
               └────────────┬─────────────┘
                            │
   ┌────────────┬───────────┼────────────┬──────────────────┐
   ▼            ▼           ▼            ▼                  ▼
┌────────┐ ┌──────────┐ ┌──────────┐ ┌────────┐ ┌────────────────────┐
│Ingest. │ │Extraction│ │Comparais.│ │  NLI   │ │ Recherche + RAG    │
│PDF (F1)│ │clauses   │ │clauses   │ │  (F4)  │ │ avec abstention    │
│PyMuPDF │ │  (F2)    │ │  (F3)    │ │        │ │       (F5)         │
└───┬────┘ └────┬─────┘ └────┬─────┘ └───┬────┘ └─────────┬──────────┘
    │           │            │           │                │
    └───────────┴────────────┴─────┬─────┴────────────────┘
                                   ▼
               ┌──────────────────────────────────────┐
               │ PostgreSQL + pgvector (Docker)       │
               │ contrats, segments + provenance (F7),│
               │ résultats, vecteurs                  │
               └──────────────────────────────────────┘

  Hors application : entraînement et évaluation des modèles
  (scikit-learn, PyTorch/Transformers), suivis dans MLflow.
```

## Données : deux mondes séparés

| | Données d'entraînement et d'évaluation | Base de l'application |
|---|---|---|
| **Contenu** | CUAD, ContractNLI, annotations humaines sur contrats réels | Contrats importés par l'utilisateur, segments, résultats d'analyse, vecteurs |
| **Stockage** | Fichiers dans `data/`, non versionnés, sauf `data/annotations/` (références sans texte, D-003) | PostgreSQL + pgvector, dans Docker |
| **Usage** | Entraîner et évaluer les modèles (découpage entraînement / validation / test) | Faire fonctionner l'outil |
| **Règle** | Le jeu de test ne sert **jamais** à régler un modèle. Aucune donnée synthétique. | Chaque résultat garde sa provenance (page, positions). |

## Structure du dépôt (prévue, susceptible d'évoluer)

```
ContractGuardian/
├── README.md             # Ce fichier
├── .gitignore
├── docs/                 # Documentation du projet
│   ├── CONVENTIONS.md
│   ├── PROGRESS.md
│   └── decisions.md
├── src/cg/               # Code Python (un README.md par sous-dossier)
│   ├── ingestion/        # F1
│   ├── extraction/       # F2
│   ├── comparison/       # F3
│   ├── nli/              # F4
│   ├── retrieval/        # F5
│   └── api/              # API FastAPI
├── frontend/             # Interface React (F6)
├── training/             # Scripts d'entraînement des modèles
├── evaluation/           # Scripts d'évaluation (métriques, rapports)
├── tests/                # Tests automatisés (pytest)
├── notebooks/            # Explorations
├── data/
│   ├── raw/              # Données brutes : CUAD, ContractNLI, PDF (non versionnées)
│   ├── processed/        # Données préparées (non versionnées)
│   └── annotations/      # Nos annotations : références seulement, sans texte (versionnées, D-003)
├── models/               # Modèles entraînés (non versionnés)
└── docker-compose.yml    # PostgreSQL + pgvector
```

## Installation (macOS)

Prérequis : Homebrew, Python 3.11, Git, Docker Desktop, Node.js 24, Ollama 0.40 (versions de
référence : `docs/decisions.md`, D-031).

```bash
python3.11 -m venv .venv && source .venv/bin/activate     # Python 3.11 (jamais le python3 du système)
python -m pip install -r requirements-lock.txt            # versions EXACTES (gel, D-031) ; requirements.txt = dépendances directes
cp .env.example .env                                     # puis choisir un mot de passe
open -a Docker && docker compose up -d                   # PostgreSQL 17 + pgvector 0.8.7 (db/init/001 à 005)
python -m pytest                                         # tests (certains sont ignorés sans données ni modèles)
cd frontend && npm ci && cd ..                           # versions exactes de package-lock.json
ollama pull qwen3-vl:8b-instruct                         # LLM local (≈ 6 Go)
```

**Données** (non versionnées, voir `docs/data_provenance.md`) : CUAD v1 dans `data/raw/cuad/`,
`data.zip` officiel dans `data/raw/cuad_official/`, ContractNLI dans `data/raw/contractnli/`.
**Préparation et modèles** (dans l'ordre, avec `PYTHONPATH=src`) :
`cg.datasets.creer_splits`, `cg.datasets.preparer_segments`, `cg.datasets.preparer_segments_pdf`,
`cg.datasets.preparer_segments_contractnli`, `training/transformer_extraction.py` (avec et sans
`--poids-racine`), `training/sauvegarder_tfidf_resiliation.py`, `training/nli_contractnli.py`,
`cg.recherche.indexer`, `cg.ingestion.completer_metadonnees`, `cg.explicatif.collecte`,
`cg.explicatif.indexer`, puis `evaluation/calibration_f2_nli.py` (certitude affichée). Les modèles sont
écrits dans `models/` (non versionné) ; `python -c "from cg.gel import verifier_modeles; print(verifier_modeles())"`
vérifie qu'ils sont identiques aux modèles figés (empreintes SHA-256).

## Interface (direction visuelle A, D-035)

Interface React + Tailwind CSS, sobre et institutionnelle : en-tête avec le bandeau permanent « aide à la
lecture, pas un avis juridique » ; import par glisser-déposer ; écrans **Accueil, Synthèse, Document** (PDF
surligné par famille, miniatures, zoom, clic sur un surlignage ou une clause), **Clauses** (tableau filtrable et
triable, certitude « probable / possible / à confirmer », revue), **Alertes**, **Questions** (conversation :
réponse rapide, réponse rédigée vérifiée, « Expliquer un terme »), **Hypothèse**, **Comparer** (versions côte à
côte, mots changés surlignés), **Historique** (traces).

```bash
cd frontend
npm run lint && npm run build        # contrôle du code et construction
npm run test:e2e                     # 9 tests d'interface (Playwright, navigateur Microsoft Edge), dont les 3 rôles
npm run captures                     # captures de chaque écran → docs/captures/ (gardé en local)
```

## Démonstration (≈ 10 minutes)

**1. Lancer** (trois terminaux, depuis la racine du projet, `.venv` activé) :

```bash
open -a Docker && docker compose up -d && open -a Ollama
PYTHONPATH=src python -m uvicorn cg.api.app:app --port 8000      # API : http://127.0.0.1:8000/docs
cd frontend && npm run dev                                       # interface : http://localhost:5173
```

Contrôle : `curl -s localhost:8000/sante` doit afficher `"statut":"ok"`, le gel `D-031` et cinq modèles
`"conforme"`.

**Comptes (D-036), une seule fois** : schéma des comptes, mots de passe tirés au hasard dans `.env` (jamais
affichés ni commités), premier administrateur (`CG_ADMIN_NOM`), un compte de démonstration par rôle, et les
contrats déjà importés attribués à l'analyste de démonstration :

```bash
docker exec -i cg-postgres psql -U cg -d contractguardian < db/init/006_comptes.sql
PYTHONPATH=src python -m cg.comptes.creer_comptes secrets
PYTHONPATH=src python -m cg.comptes.creer_comptes admin
PYTHONPATH=src python -m cg.comptes.creer_comptes demo
PYTHONPATH=src python -m cg.comptes.creer_comptes attribuer analyste
```

**2. Scénario** (contrat de **validation** CUAD ou contrat public hors CUAD ; **jamais** un contrat de test) :

| Étape | Action dans l'interface | Ce qu'on montre |
|---|---|---|
| Importer | « Importer un contrat PDF » (≈ 10 s pour 6 à 9 pages) | Pages, segments, clauses détectées, 0 segment non traçable, pages sans texte signalées |
| Clauses | Onglet « Clauses » | 4 familles ; score, **certitude estimée**, section, page et positions ; boutons **À vérifier / Vérifié / Rejeté** |
| Document | « voir dans le PDF » sous une clause, ou onglet « Document » | Page du PDF, clauses **surlignées par famille**, passage cité encadré en rouge, navigation page par page |
| Question (extractif) | *What is the term of the agreement and when does it expire?* | Passage cité, page et positions ; réponse immédiate |
| Question (LLM) | Même question, mode « Question sur le contrat » (≈ 5 s) | Réponse **vérifiée** (citation mot pour mot + NLI), mention « à vérifier », **trace** (modèles, paramètres, passages) |
| Abstention | *Does the agreement include a liquidated damages clause?* sur un contrat qui n'en a pas | Le système **s'abstient** et donne la raison |
| Expliquer un terme | *What is a liability cap?* | Réponse tirée des documents explicatifs, **attribution** (source, licence), « information générale, pas une lecture du contrat » |
| Alertes | Onglet « Alertes (expérimental) » | Deux passages + motif ; marquer « à vérifier » |
| Hypothèse | *Some obligations of Agreement may survive termination of Agreement.* | Implique / contredit / non mentionné, évidences, certitude |
| Comparer | Importer une seconde version, onglet « Comparer V1/V2 » | Passages ajoutés, supprimés, modifiés, par famille |
| Exporter | « Exporter : PDF · JSON » | Rapport avec clauses, alertes, questions, **statuts de revue**, versions figées, limites |
| Historique | Onglet « Historique » | Toutes les questions du contrat, chacune avec sa trace |

**3. Limites à dire** (affichées sous l'avertissement) : contrats en anglais, droit commercial général,
pas d'avis juridique ; pages scannées non lues ; alertes expérimentales ; certitude indicative.

### Démonstration par rôle (D-036, ≈ 3 minutes chacun)

Comptes de démonstration : `analyste`, `relecteur`, `admin.demo` (et l'administrateur `sara`) ; mots de passe dans `.env`
(`CG_DEMO_…_MOT_DE_PASSE`). L'API vérifie les droits sur chaque route ; l'interface masque seulement les boutons.

| Rôle | Parcours | Ce qu'on montre |
|---|---|---|
| **Analyste** | Se connecter → ouvrir *QT Imaging — NXC · Distribution (V1)* → Clauses → marquer une clause « À vérifier » → Questions → Exporter → Historique | Ne voit que **ses** contrats ; « Vérifié » et « Rejeté » sont **désactivés** (réservés au relecteur) ; l'historique indique qui a fait quoi |
| **Relecteur** | Se connecter → filtre **Équipe / Mes contrats** → même contrat (« importé par analyste ») → passer la clause à « Vérifié » → Alertes : « Rejeté » → Historique | Contrats de l'**équipe** ; trois statuts ; **décisions de revue** tracées (qui, quand, ancien → nouveau statut) |
| **Administrateur** | Se connecter → **Fonctionnalités et métriques** (vue d'ensemble, puis F1 à F7) → **Registre du gel** (« Revérifier maintenant ») → **Utilisation** → **Utilisateurs** (créer un compte : mot de passe provisoire affiché une fois) → **Journal et santé** | Pour chaque fonctionnalité : ligne du référentiel d'évaluation, métriques et pourquoi, baseline face au modèle retenu, validation face au test (**test évalué une seule fois, le 2026-11-30**), essais d'entraînement (validation), conformité ; latence p50 / p95 **calculée après coup**, descriptive (D-037) ; voyant de conformité en direct ; indicateurs d'usage **non scientifiques** ; aucune question ni citation dans les traces ; aucun accès aux contrats |

Sécurité : mots de passe argon2id (10 caractères minimum), cookie de session HttpOnly, expiration après 30 min d'inactivité (8 h au plus),
blocage 15 min après 5 échecs ; un analyste qui demande le contrat d'un autre reçoit « introuvable » (404).

## Résultats

### Évaluation finale sur le test (exécution unique, 2026-11-30, D-033)

| Fonctionnalité | Mesure | Validation | **Test** (IC 95 %) |
|---|---|---|---|
| F2 (3 familles CUAD, modèle retenu) | Rappel par annotation (macro) · F1 par segment | 0,809 · 0,583 | **0,794 · 0,511** |
| F2 baselines (test) | Rappel par annotation (macro) | — | TF-IDF 0,774 ; mots-clés 0,696 ; BM25 0,352 |
| F2 confidentialité (ContractNLI) | F1 | 0,862 | **0,839** (0,811–0,863) |
| F4 NLI (ContractNLI) | Macro-F1 | 0,717 | **0,716** (0,693–0,738) |
| F5 recherche (hybride BM25) | Rappel@5 · MRR | 0,602 · 0,469 | **0,618 · 0,486** |
| F5 RAG + vérification NLI | Exactitude équilibrée · réponses fausses / données | 0,560 · 0,575 | **0,607** (0,545–0,673) **· 0,553** |

Rapport brut : `docs/analyses/test_final.md` ; lecture : `docs/analyses/test_final_lecture.md`. La précision de
F2 baisse sur le test (0,34 à 0,44 au lieu de 0,50) : les clauses détectées restent **à vérifier**.


| Fonctionnalité | Jeu d'évaluation | Métrique | Baseline | Modèle final | Date |
|---|---|---|---|---|---|
| F2 Extraction | **Validation** CUAD (61 contrats, 8 253 segments) | Macro-F1 (3 familles) | Mots-clés : 0,247 · TF-IDF + rég. log. : **0,669** | — | 2026-11-22 |
| F2 · durée | Validation | F1 (P / R) | Mots-clés 0,180 (0,10 / 0,80) · TF-IDF **0,727** (0,79 / 0,67) | — | 2026-11-22 |
| F2 · résiliation | Validation | F1 (P / R) | Mots-clés 0,304 (0,21 / 0,53) · TF-IDF **0,521** (0,51 / 0,54) | — | 2026-11-22 |
| F2 Extraction (segments PDF, blocs) | **Validation** (61 contrats, 11 465 segments PDF) | Macro-F1 · macro rappel par annotation | TF-IDF entraîné sur CUAD : 0,643 · 0,719 — entraîné sur PDF : **0,656 · 0,724** | — | 2026-11-23 |
| F2 · confidentialité | **Dev** ContractNLI (61 NDA, 2 872 segments) | F1 (P / R) | Mots-clés : 0,580 (0,43 / 0,88) · TF-IDF : 0,830 | Transformer (legal-bert-small) : **0,862** (0,85 / 0,87) | 2026-11-23 |
| F2 Extraction (segments PDF, 3 familles) | **Validation** | Macro-F1 · macro rappel par annotation | TF-IDF : 0,656 · 0,724 | Transformer (legal-bert-small, poids atténué) : 0,625 · **0,773** | 2026-11-23 |
| F4 NLI (ContractNLI) | **Dev** (61 NDA, 1 037 couples) | Exactitude · macro-F1 · évidences F1 | Classe majoritaire : 0,681 · 0,633 · — | Transformer (paires) : **0,778 · 0,717 · 0,630** | 2026-11-23 |
| F5 Recherche (questions CUAD) | **Validation** (61 contrats, 809 questions avec réponse) | rappel@1 · @3 · @5 · @10 · MRR | Texte intégral PostgreSQL : 0,208 · 0,417 · 0,518 · 0,638 · 0,334 ; BM25 : 0,347 · 0,519 · 0,585 · 0,672 · 0,447 ; embeddings : 0,313 · 0,468 · 0,543 · 0,642 · 0,411 ; hybride PostgreSQL : 0,323 · 0,503 · 0,586 · 0,682 · 0,433 | **Hybride BM25 + embeddings : 0,368 · 0,532 · 0,602 · 0,696 · 0,469** | 2026-11-26 |
| F5 Réponse avec abstention | **Validation** (2 492 questions) | Exactitude équilibrée | Toujours s'abstenir : 0,500 | Extractif : 0,521 | 2026-11-23 |
| F2 Baseline BM25 (séance 3) | **Validation**, critère de D-012 | Rappel par annotation (précision ≥ 0,50) | Mots-clés : 0,750 · 0,562 · 0,784 (précision 0,09 à 0,21) | BM25 : 0,197 (durée) ; résiliation et responsabilité non admissibles | 2026-11-30 |
| Calibration (séance 3) | Validation CUAD, dev ContractNLI | ECE brut → calibré | — | F2 : 0,006–0,078 → 0,001–0,013 ; NLI document : 0,213 → 0,049 | 2026-11-30 |
| F5 RAG + LLM local (**référence, séance 2**) | **Validation**, 200 questions (70 avec réponse) | Exactitude équilibrée · réponses fausses / données | Extractif (BM25) : 0,480 · 32 sur 41 | RAG hybride BM25 + NLI 0,85 (réglé sur le train) : **0,560 · 23 sur 40** (4,2 s par question) ; avec corpus explicatif : 0,548 · 25 sur 42 (9,8 s) | 2026-11-26 |
| F5 RAG + LLM local (séance 1) | **Validation**, 200 questions (70 avec réponse) | Exactitude équilibrée · réponses fausses / données | Extractif : 0,477 · 24 sur 30 | RAG qwen3-vl:8b-instruct : 0,529 · 71 sur 102 ; **+ vérification NLI : 0,561 · 35 sur 57** (8,1 s par question) | 2026-11-26 |
| F5 RAG + LLM local (indicatif, remplacé) | Validation, 20 questions | Exactitude équilibrée · réponses fausses | Extractif : 0,423 · 2 sur 2 | RAG qwen3-vl:8b : 0,643 · 0 sur 2 | 2026-11-24 |
| F2 · responsabilité | Validation | F1 (P / R) | Mots-clés 0,257 (0,16 / 0,71) · TF-IDF **0,758** (0,89 / 0,66) | — | 2026-11-22 |

*Chiffres de **validation**, optimistes car les seuils y sont réglés (D-006). Le jeu de test n'a
pas été ouvert. Tâche différente de l'article CUAD : chiffres non comparables (D-004).*

## Documentation

- [docs/CONVENTIONS.md](docs/CONVENTIONS.md) : règles absolues, conventions de code et de Git, définition de « terminé ».
- [docs/PROGRESS.md](docs/PROGRESS.md) : journal des séances et bilans hebdomadaires.
- [docs/decisions.md](docs/decisions.md) : registre des décisions techniques.
- [docs/rapport/](docs/rapport/README.md) : éléments pour le rapport (courbes d'apprentissage, matrices de confusion et
  PR-AUC sur la validation, réglages, ressources, annexes, résultats publiés, risques et tâches, longueur des clauses,
  protocole de robustesse rédactionnelle de F5).

## Équipe

- **Sara-hjd**
- **ILyas394**
- **Encadrant** : *à compléter*
