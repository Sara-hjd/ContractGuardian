# Registre des risques et tableau des tâches

**Sources** :
- les risques viennent du tableau 2.3 du brouillon du rapport (version du 2026-12-21), qui reprend le
  cahier des charges ContractGuardian (section 11) ;
- la répartition indicative vient du cahier des charges (section 13 : étudiant A « modèles et évaluation »,
  étudiant B « recherche, application et intégration ») ;
- les dates viennent de `docs/PROGRESS.md`.

**Règle suivie** : ce qui n'est pas écrit dans le journal est marqué « **à confirmer** ». Le journal ne
dit pas qui était responsable de chaque risque : la colonne « Responsable » est donc **entièrement une
proposition**, à valider par Sara et Ilyas. Elle s'appuie sur ce que le registre des décisions et le
journal montrent (décisions signées par Sara, annotations prévues par les deux membres).

## 1. Registre des risques

| Risque | Probabilité | Impact | Mesure appliquée | État | Responsable (proposé) | Justification de la proposition |
|---|---|---|---|---|---|---|
| Le NLI ne se transfère pas aux paires de clauses | Élevée | Élevé | F3 validée séparément sur un mini-jeu ; F3 classée expérimentale | Actif, annotations en attente | Binôme — à confirmer | La double annotation des 47 paires et le kappa exigent les deux membres (D-018, D-020). |
| Dérapage de périmètre | Élevée | Élevé | Registre de décisions ; extensions seulement après le MVP | Maîtrisé | Sara — à confirmer | Les décisions D-001 à D-037 sont acceptées et datées par Sara. |
| Fuite du test vers la sélection | Moyenne | Élevé | Chargement du test verrouillé par le code ; gel ; ouverture signée | Maîtrisé | Sara — à confirmer | D-031 (gel) et D-033 (ouverture) sont signées par Sara. |
| Calcul limité (pas de GPU NVIDIA) | Moyenne | Moyen | Legal-BERT small, entraînement sur la puce Apple (MPS) ; LLM 8B local | Maîtrisé | Sara — à confirmer | Les entraînements ont été faits sur sa machine (MacBook Pro M4 Pro, 24 Go). |
| Extraction PDF imparfaite | Moyenne | Moyen | Statut d'extraction par segment ; pages scannées détectées et signalées | Partiel (pas d'OCR) | Binôme — à confirmer | Le cahier confie l'ingestion PDF à l'étudiant B ; la répartition réelle n'est pas écrite. |
| Licences non conformes | Moyenne | Élevé | Notice de provenance ; CC BY 4.0 vérifiées ; EDGAR public | Maîtrisé | Sara — à confirmer | La notice `docs/data_provenance.md` est rédigée dans les séances de Sara. |
| Annotations subjectives | Moyenne | Moyen | Grille écrite (D-020), double annotation, kappa de Cohen | Annotations à faire | Binôme — à confirmer | Les annotations F3 et F5 sont faites par Sara et Ilyas, jamais par un outil (règle du projet). |
| Données personnelles dans la base | Faible | Élevé | Suppression complète d'un document personnel importé par erreur | Traité | Sara — à confirmer | La suppression du CV est notée dans D-036 (correction de Sara). |
| Secrets publiés sur un dépôt public | Moyenne | Élevé | `.env` hors dépôt, `.gitignore` sur données et modèles | Maîtrisé | Binôme — à confirmer | Les deux membres poussent sur le dépôt public ; la règle 5 s'applique à tous. |

### Risques du cahier technique « 360 » absents du tableau 2.3

Le cahier technique « ContractGuardian 360 » (section 12) cite quatre autres risques. Ils sont utiles si
D-021 retient ce cahier.

| Risque (cahier 360) | Mesure prévue par le cahier | Ce qui a été fait dans le projet | Responsable (proposé) |
|---|---|---|---|
| Corpus anglais | Démarrer en anglais ; annoncer la limite de transposition | Limite affichée dans l'application et dans l'export (« contrats commerciaux rédigés en anglais ») | Binôme — à confirmer |
| Fausse contradiction | Comparer portée, exceptions et parties ; signaler « à examiner » plutôt qu'un verdict | Alertes F3 « expérimentales », formulées comme des points à relire (D-018, D-020) | Binôme — à confirmer |
| Confidentialité | Contrats autorisés, contrôle d'accès, pas d'envoi non consenti à des API externes | Tout tourne en local (LLM Ollama) ; comptes et droits par rôle (D-036) | Sara — à confirmer |
| Surcharge agents | Un orchestrateur lisible, des outils déterministes, un journal des décisions | Un seul graphe RAG (LangGraph) et une trace par opération (F7) | Sara — à confirmer |

## 2. Tableau des tâches et durées

- **Durée prévue** : le cahier des charges fixe **une semaine par étape** (S1 à S8, section 12) ; c'est
  la seule estimation écrite. Les tâches hors de ces étapes n'ont **pas d'estimation écrite** (à confirmer).
- **Dates réelles** : titres des séances de `docs/PROGRESS.md`.
- **Durée réelle** : en jours calendaires, de la première à la dernière séance de la tâche. Le temps
  de travail effectif (en heures) **n'est pas écrit** dans le journal.

| Tâche | Étape du cahier | Durée prévue | Dates réelles (PROGRESS) | Durée réelle | Remarque |
|---|---|---|---|---|---|
| Cadrage, dépôt, environnement Python | S1 Cadrage | 1 semaine | 2026-11-15 | 1 jour | |
| Données CUAD : téléchargement, exploration, partitions (D-004, D-005) | S2 Validation | 1 semaine | 2026-11-16 ; 2026-11-22 | 7 jours (2 séances) | |
| Baselines F2 mots-clés et TF-IDF (D-006) | S4 Baseline (avancée) | 1 semaine | 2026-11-22 | 1 jour | Faite avant l'ingestion PDF (D-006) |
| Lecture PDF, alignement, segmentation, PostgreSQL + pgvector (D-007 à D-011) | S3 Données | 1 semaine | 2026-11-22 → 2026-11-23 | 2 jours | |
| ContractNLI et famille confidentialité (D-009) | S3 / S5 | à confirmer | 2026-11-23 | 1 jour | |
| Transformer F2, critère de choix, NLI F4 (D-012 à D-014) | S5 Comparaison | 1 semaine | 2026-11-23 | 1 jour | Durée d'un entraînement F2 : estimée à ≈ 45 min dans D-012, mesurée à ≈ 46,5 min (voir `04_ressources.csv`) |
| Recherche hybride et RAG avec abstention (D-015 à D-017) | S4 Baseline | 1 semaine | 2026-11-23 | 1 jour | |
| Préparation de F3 (paires, grille) (D-018) | S5 Comparaison | 1 semaine | 2026-11-24 | 1 jour | |
| F6 (interface et API) et LLM | S6 MVP | 1 semaine | 2026-11-24 | 1 jour | |
| Audit de conformité, grille F3 à trois étiquettes, RAG de référence (D-020 à D-022) | à confirmer | à confirmer | 2026-11-25 → 2026-11-26 | 2 jours | Mesure de référence du RAG estimée à ≈ 4 h dans le journal (séance du 2026-11-24) |
| BM25, seuil d'abstention, corpus explicatif, fidélité (D-023 à D-026) | à confirmer | à confirmer | 2026-11-26 → 2026-11-27 | 2 jours | |
| Métadonnées des segments, BM25 de F2, calibration, gel (D-027 à D-031) | S7 Qualité | 1 semaine | 2026-11-30 | 1 jour | |
| Application complète, dépendances figées, gel déclaré | S6 MVP | 1 semaine | 2026-11-30 | 1 jour | |
| Corpus personnel et évaluation finale unique sur le test (D-033, D-034) | S7 Qualité | 1 semaine | 2026-11-30 | 1 jour | Test exécuté une seule fois |
| Nouvelle interface (D-035) | S6 MVP | 1 semaine | 2026-11-30 | 1 jour | |
| Sessions par rôle et tableau de bord administrateur (D-036) | hors cahier (demande de l'encadrant) | à confirmer | 2026-12-15 | 1 jour | |
| Métriques par fonctionnalité (D-037) | S7 Qualité | 1 semaine | 2026-12-20 | 1 jour | |
| Éléments pour le rapport (ce dossier) | S8 Soutenance | 1 semaine | 2026-12-21 | 1 jour | |
| Annotations humaines F3 (47 paires) et F5 (25 questions, 50 réponses) | S5 / S7 | à confirmer | non commencées (au 2026-12-21) | — | À faire par Sara et Ilyas |
| Rapport final, supports, vidéo, soutenance | S8 Soutenance | 1 semaine | à venir | — | à confirmer |

Les dates du journal regroupent plusieurs tâches par jour (par exemple cinq séances le 2026-11-23). Une
« durée réelle » de 1 jour veut donc dire que la tâche a été **faite dans la journée**, pas qu'elle a
pris une journée de travail.
