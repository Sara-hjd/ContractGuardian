# Annexe B — Dictionnaire des données (tables et colonnes principales)

Cette annexe est la version courte de `docs/DICTIONNAIRE_DONNEES.md`. Elle y ajoute les tables des comptes
(D-036, `db/init/006_comptes.sql`). La liste des tables et des colonnes a été vérifiée le 2026-12-21 sur la
base réelle (`information_schema.columns`) : 13 tables. La base PostgreSQL n'est **jamais commitée** (règle 5).

**Conventions** : `debut` et `fin` sont des positions de caractères dans `contrats.texte_complet`, la fin
étant exclue (`texte[debut:fin]`). Les pages sont numérotées à partir de 1. Les familles de clauses sont
`durée`, `résiliation`, `responsabilité` et `confidentialité`.

## 1. Documents et segments (F1)

| Table | Colonnes principales | Rôle |
|---|---|---|
| `contrats` | `id`, `titre` (unique), `source` (`cuad` ou `import`), `nom_fichier`, `empreinte_sha256`, `mode_extraction`, `texte_complet`, `nb_pages`, `importe_le`, `chemin_pdf`, `proprietaire_id` → `utilisateurs` | Un document. Toutes les positions renvoient à `texte_complet`. |
| `pages` | `contrat_id` + `numero` (clé), `debut`, `fin`, `statut_extraction` (`texte`, `peu_de_texte`, `sans_texte`), `largeur`, `hauteur` | Une page, son extrait de texte, et la détection des pages scannées (D-028). |
| `segments` | `id`, `contrat_id`, `page`, `debut`, `fin`, `texte`, `tsv` (mots racinisés, BM25), `embedding` (vecteur 384, bge-small), `section`, `statut_extraction`, `rectangles` (JSON `[page, x0, y0, x1, y1]`) | L'unité de toutes les analyses (D-001), avec sa provenance et ses rectangles de surlignage. |

## 2. Résultats, revues et traçabilité (F2 à F7)

| Table | Colonnes principales | Rôle |
|---|---|---|
| `resultats` | `id`, `segment_id`, `tache` (`extraction`), `etiquette` (famille), `score` (probabilité brute), `modele`, `cree_le` | Une clause détectée par F2. La décision compare `score` au seuil figé (D-031). |
| `executions` | `id` (trace), `contrat_id`, `type` (`question_extractif`, `question_rag`, `explication`, `nli`, `alertes`, `comparaison`, `export`), `entree`, `versions`, `passages`, `resultat` (JSON), `duree_s`, `cree_le`, `utilisateur_id` | La trace de chaque opération (F7) : versions figées, passages récupérés et résultat. |
| `revues` | `id`, `contrat_id`, `cible` (`clause`, `alerte`, `reponse`), `cle`, `statut` (`a_verifier`, `verifie`, `rejete`), `note`, `maj_le`, `maj_par` → `utilisateurs` | Le statut actuel de la revue humaine d'un élément. |
| `decisions_revue` | `id`, `contrat_id`, `cible`, `cle`, `ancien_statut`, `nouveau_statut`, `note`, `utilisateur_id`, `quand` | L'historique des changements de statut : qui, quand, ancien et nouveau statut (D-036). |

## 3. Corpus explicatif (F5, D-023, D-027)

| Table | Colonnes principales | Rôle |
|---|---|---|
| `sources_explicatives` | `id`, `cle`, `titre`, `url`, `url_version`, `editeur`, `licence`, `attribution`, `date_version`, `consulte_le`, `sha256`, `texte_complet` | Une source ouverte, sa version exacte et l'attribution à afficher. |
| `segments_explicatifs` | `id`, `source_id`, `debut`, `fin`, `texte`, `page`, `section`, `tsv`, `embedding` | Un passage d'une source, avec sa provenance. Il est séparé des contrats. |

## 4. Comptes et sessions (D-036)

| Table | Colonnes principales | Rôle |
|---|---|---|
| `utilisateurs` | `id`, `nom` (unique, `[a-z0-9._-]{3,40}`), `role` (`analyste`, `relecteur`, `administrateur`), `mot_de_passe` (empreinte argon2id, jamais le mot de passe), `actif`, `cree_le`, `derniere_connexion`, `derniere_activite` | Un compte. Il n'est jamais supprimé, seulement désactivé. |
| `sessions` | `jeton_empreinte` (clé), `utilisateur_id`, `cree_le`, `expire_le`, `derniere_activite`, `revoquee_le` | Une session ouverte. Seule l'empreinte du jeton est stockée. |
| `tentatives_connexion` | `id`, `nom`, `adresse`, `reussie`, `quand` | Le journal des connexions, qui sert au blocage après 5 échecs. |

## 5. Fichiers commités (exceptions de la règle 5, sans aucun texte de contrat)

| Fichier | Colonnes | Contenu |
|---|---|---|
| `data/splits/cuad_v1_splits.json` | titre → `train` / `val` / `test` ; paramètres du tirage | Le découpage par contrat (D-004, D-005). |
| `data/annotations/f3_paires/paires_v1.csv` | `id_paire`, `type`, `titre`, `page_a`, `debut_a`, `fin_a`, `categories_a`, `page_b`, `debut_b`, `fin_b`, `categories_b` | Les 47 paires de clauses à annoter (D-018). |
| `data/annotations/f3_paires/annotations_<annotateur>.csv` | `id_paire`, `annotateur`, `etiquette`, `date` | Les étiquettes F3 (D-020). |
| `data/annotations/f5_questions/questions_v1.csv` | `id_question`, `mode`, `titre`, `question`, `avec_reponse`, `page`, `debut`, `fin`, `auteur`, `date` | Les 25 questions F5. |
| `data/annotations/f5_fidelite/reponses_v1.csv` et `annotations_<annotateur>.csv` | `id_reponse`, `configuration`, `titre`, `categorie`, `segments_cites` ; `annotateur`, `etiquette`, `date` | Les 50 réponses à juger pour la fidélité (D-026). |

## 6. Fichiers locaux principaux, jamais commités

| Emplacement | Contenu |
|---|---|
| `data/raw/cuad/`, `data/raw/contractnli/` | Les jeux de données d'origine (provenance dans `docs/data_provenance.md`). |
| `data/processed/cuad_pdf_segments_fusion0.jsonl` | Les segments PDF de CUAD avec leurs familles (`titre`, `jeu`, `debut`, `fin`, `texte`, `categories`, `familles`). |
| `data/processed/evaluation_finale_{val,test}.json` | Les résultats agrégés de l'évaluation finale (D-033), avec des chiffres seulement. |
| `models/` | Les modèles entraînés et `calibration.json` (empreintes dans `src/cg/gel.py`). |
| `mlflow.db` | Le suivi des expériences. |
| `.env` | Les paramètres locaux et les secrets (le modèle sans valeurs est `.env.example`). |
