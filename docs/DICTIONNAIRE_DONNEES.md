# Dictionnaire des données — ContractGuardian

*Livrable du cahier des charges (section 14). Mis à jour le 2026-11-30 (séance 4). Pour chaque table,
fichier et colonne : son contenu, son type, son origine, et s'il est **commité** dans le dépôt public
(règle 5 : jamais de données, de modèles ni de secrets, sauf `data/annotations/` et `data/splits/`).*

**Conventions communes**
- **Positions** (`debut`, `fin`) : positions de **caractères** dans le texte complet du document, comme
  en Python (`texte[debut:fin]`), la fin étant exclue. En SQL : `substring(texte from debut + 1 for fin - debut)`.
- **Pages** : numérotées à partir de 1, comme dans un lecteur PDF.
- **Familles** : `durée`, `résiliation`, `responsabilité`, `confidentialité` (D-002, D-009).

## 1. Base PostgreSQL (Docker, `db/init/001` à `005`) — jamais commitée

### `contrats` — un document (contrat CUAD ou PDF importé)
| Colonne | Type | Contenu |
|---|---|---|
| `id` | entier | Identifiant. |
| `titre` | texte, unique | Titre CUAD exact, ou nom du fichier importé (suffixe « (import n) » si déjà pris). |
| `source` | texte | `cuad` ou `import`. |
| `nom_fichier`, `empreinte_sha256` | texte | Fichier PDF d'origine et son empreinte (détecter un double import). |
| `mode_extraction` | texte | Par exemple `pymupdf-1.28.2/blocs` (D-008). |
| `texte_complet` | texte | Texte sur lequel portent **toutes** les positions. |
| `nb_pages` | entier | Nombre de pages du PDF. |
| `importe_le` | date et heure | Date d'import. |
| `chemin_pdf` | texte | PDF d'origine, relatif à la racine (`data/raw/cuad/…` ou `data/imports/<empreinte>.pdf`). |

### `pages` — une page d'un contrat
| Colonne | Type | Contenu |
|---|---|---|
| `contrat_id`, `numero` | entiers (clé) | Contrat et numéro de page. |
| `debut`, `fin` | entiers | Place de la page dans `texte_complet`. |
| `statut_extraction` | texte | `texte`, `peu_de_texte` (< 200 caractères) ou `sans_texte` (scan : OCR nécessaire) (D-028). |
| `largeur`, `hauteur` | réels | Dimensions en points PDF (pour l'affichage). |

### `segments` — un passage d'un contrat (unité de toutes les analyses)
| Colonne | Type | Contenu |
|---|---|---|
| `id` | entier | Identifiant (cité partout : règle 1). |
| `contrat_id`, `page` | entiers | Contrat et page du début du segment. |
| `debut`, `fin`, `texte` | entiers, texte | Positions et texte (`texte_complet[debut:fin] == texte`, testé). |
| `tsv` | tsvector (calculé) | Mots racinisés en anglais (recherche par mots, BM25 : D-015, D-024). |
| `embedding` | vecteur(384) | Vecteur bge-small-en-v1.5 (recherche par le sens, D-015). |
| `section` | texte | Dernier titre repéré avant le segment (heuristique, D-028). |
| `statut_extraction` | texte | Statut de sa page (D-028). |
| `rectangles` | JSON | Liste de `[page, x0, y0, x1, y1]` (points PDF, origine en haut à gauche) : surlignage (D-028). |

### `resultats` — une clause détectée (F2)
| Colonne | Type | Contenu |
|---|---|---|
| `id` | entier | Identifiant (clé des revues de clauses). |
| `segment_id` | entier | Segment concerné. |
| `tache` | texte | `extraction`. |
| `etiquette` | texte | Famille détectée. |
| `score` | réel | Probabilité brute du modèle (la décision compare ce score au seuil figé, D-031). |
| `modele` | texte | Modèle qui a produit le résultat (F7). |
| `cree_le` | date et heure | Date. |

### `revues` — revue humaine (« à vérifier »)
| Colonne | Type | Contenu |
|---|---|---|
| `contrat_id` | entier | Contrat. |
| `cible` | texte | `clause`, `alerte` ou `reponse`. |
| `cle` | texte | Clause : `resultats.id` ; alerte : « segmentA-segmentB » ; réponse : `executions.id`. |
| `statut` | texte | `a_verifier`, `verifie` ou `rejete`. |
| `note` | texte | Remarque libre de l'utilisateur (base locale uniquement). |
| `maj_le` | date et heure | Dernière modification. |

### `executions` — traçabilité de chaque réponse et alerte (F7)
| Colonne | Type | Contenu |
|---|---|---|
| `id` | entier | Numéro de trace (renvoyé comme `trace_id`). |
| `contrat_id` | entier ou vide | Contrat (vide pour « Expliquer un terme »). |
| `type` | texte | `question_extractif`, `question_rag`, `explication`, `nli`, `alertes`, `comparaison`. |
| `entree` | JSON | Question, hypothèse ou paramètres de l'opération. |
| `versions` | JSON | Modèles figés (empreintes), seuils, paramètres du LLM (`cg.gel.description()`). |
| `passages` | JSON | Passages récupérés : segment, page, positions, rangs, scores. |
| `resultat` | JSON | Réponse, citations, abstention et raison, étiquette… |
| `duree_s`, `cree_le` | réel, date | Durée et date. |

### `sources_explicatives` et `segments_explicatifs` — corpus explicatif (D-023), séparés des contrats
| Colonne | Contenu |
|---|---|
| `sources_explicatives` : `cle`, `titre`, `url`, `url_version`, `editeur`, `licence`, `attribution`, `date_version`, `consulte_le`, `sha256`, `texte_complet` | Une source ouverte, sa version exacte, sa licence et l'attribution à afficher. |
| `segments_explicatifs` : `source_id`, `debut`, `fin`, `texte`, `page` (PDF, sinon vide), `section`, `tsv`, `embedding` | Un passage d'une source, avec sa provenance. |

## 2. Fichiers commités (exceptions de la règle 5 : **références seulement, jamais de texte**)

| Fichier | Colonnes | Contenu |
|---|---|---|
| `data/splits/cuad_v1_splits.json` | titre → `train` / `val` / `test` ; paramètres du tirage | Découpage par contrat (D-004, D-005). |
| `data/annotations/f3_paires/paires_v1.csv` | `id_paire`, `type`, `titre`, `page_a`, `debut_a`, `fin_a`, `categories_a`, `page_b`, `debut_b`, `fin_b`, `categories_b` | Les 47 paires de clauses à annoter (D-018). |
| `data/annotations/f3_paires/annotations_<annotateur>.csv` | `id_paire`, `annotateur`, `etiquette`, `date` | Étiquette F3 : `POTENTIELLEMENT_INCOMPATIBLE`, `COMPATIBLE`, `INFORMATION_INSUFFISANTE` (D-020). |
| `data/annotations/f5_questions/questions_v1.csv` | `id_question`, `mode`, `titre`, `question`, `avec_reponse`, `page`, `debut`, `fin`, `auteur`, `date` | Les 25 questions F5 (20 sur un contrat, 5 de définition ; D-027). |
| `data/annotations/f5_fidelite/reponses_v1.csv` | `id_reponse`, `configuration`, `titre`, `categorie`, `segments_cites` | Les 50 réponses à juger (D-026). |
| `data/annotations/f5_fidelite/annotations_<annotateur>.csv` | `id_reponse`, `annotateur`, `etiquette`, `date` | `FIDELE`, `PARTIELLEMENT_FIDELE`, `NON_FIDELE`. |

Le test `tests/test_annotations.py` vérifie les colonnes, la longueur des valeurs et les étiquettes.

## 3. Fichiers locaux, jamais commités

| Emplacement | Contenu |
|---|---|
| `data/raw/cuad/`, `data/raw/contractnli/` | Jeux de données d'origine (provenance : `docs/data_provenance.md`). |
| `data/raw/explicatif/` | Sources explicatives téléchargées et `manifeste.json` (empreintes, révisions). |
| `data/imports/` | PDF importés par l'application (`<empreinte>.pdf`). |
| `data/processed/cuad_pdf_segments_fusion0.jsonl` | Segments PDF CUAD avec familles : `titre`, `jeu`, `debut`, `fin`, `texte`, `categories`, `familles` (entraînement et validation de F2). |
| `data/processed/rag_llm_reponses.jsonl` | Réponses du RAG sur les 200 questions de validation : `configuration`, `titre`, `categorie`, `abstention`, `raison`, `segments_cites`, `reponse`, `explications`, `duree`. |
| `data/processed/rag_reglage_train*.jsonl` | Réponses sur les 200 questions de réglage du train (+ `p_nli`, `juste`) (D-025). |
| `data/processed/f3_paires_a_lire.md`, `f5_fidelite_a_lire.md` | Texte à lire pour annoter (contient du texte de contrats). |
| `models/` | Modèles entraînés et `calibration.json` (empreintes dans `src/cg/gel.py`, D-031). |
| `mlflow.db`, `mlartifacts/` | Suivi des expériences (MLflow). |
| `.env` | Paramètres locaux (base, LLM) ; modèle : `.env.example`. |

## 4. Variables de configuration (`.env`, `src/cg/config.py`)

| Variable | Défaut | Rôle |
|---|---|---|
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_HOST`, `POSTGRES_PORT` | — | Connexion à la base (secret : jamais commité). |
| `CG_LLM_MODELE` | `qwen3-vl:8b-instruct` | LLM local (D-022). |
| `CG_LLM_URL` | `http://127.0.0.1:11434` | Ollama. |
| `CG_LLM_TEMPERATURE`, `CG_LLM_TOP_P`, `CG_LLM_TOP_K`, `CG_LLM_NUM_PREDICT` | 0,6 ; 0,95 ; 20 ; 4096 | Réglages du LLM (graine fixe 0). |
