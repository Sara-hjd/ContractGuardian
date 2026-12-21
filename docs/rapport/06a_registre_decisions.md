# Annexe A — Registre des décisions (résumé)

Ce tableau résume `docs/decisions.md`, qui reste la source de référence (contexte, options, mesures, mise
en œuvre). La date est celle de la proposition et le statut celui écrit dans le registre. Le numéro D-009
a été rédigé après D-011, ce qui explique sa place dans le fichier.

| N° | Titre | Date | Statut | En une phrase |
|---|---|---|---|---|
| D-001 | Le segment comme unité de base | 2026-11-15 | Acceptée (Sara, 2026-11-22) | Toute sortie (clause, alerte, réponse) porte sur un segment du contrat avec sa page et ses positions de début et de fin. |
| D-002 | La famille « confidentialité » est absente de CUAD | 2026-11-15 | Acceptée (Sara, 2026-11-22) | La confidentialité est apprise sur les passages d'évidence de ContractNLI (données réelles) et comparée à une baseline par mots-clés. |
| D-003 | Versionner les annotations, sans le texte des contrats | 2026-11-15 | Acceptée | `data/annotations/` est commité, mais il ne contient que des références (contrat, positions, étiquette, annotateur, date). |
| D-004 | Découpage entraînement / validation / test de CUAD | 2026-11-22 | Acceptée (Sara, 2026-11-22) | Le test est le test officiel de CUAD, et le train officiel est découpé par contrat en 85 % entraînement et 15 % validation. |
| D-005 | Où stocker le fichier des splits, et faut-il le commiter ? | 2026-11-22 | Acceptée (Sara, 2026-11-22) | `data/splits/cuad_v1_splits.json` est commité (titres et paramètres du tirage, sans texte). |
| D-006 | Protocole des baselines d'extraction (F2) et ordre du planning | 2026-11-22 | Acceptée (Sara, 2026-11-22) | Les baselines mots-clés et TF-IDF sont faites avant l'ingestion PDF, avec un protocole écrit et réglées sur la validation. |
| D-007 | Méthode d'alignement des annotations CUAD sur le texte PDF | 2026-11-23 | Acceptée (Sara, 2026-11-23) | Les annotations sont placées par correspondance exacte après normalisation, et celles qu'on ne retrouve pas sont comptées puis exclues. |
| D-008 | Segmentation des PDF : texte brut ou blocs PyMuPDF | 2026-11-23 | Acceptée (Sara, 2026-11-23) | Les PDF sont segmentés à partir des blocs PyMuPDF (2 % de segments au plafond, contre 18,8 % avec le texte brut). |
| D-009 | Famille « confidentialité » : adapter ContractNLI et choisir les négatifs | 2026-11-23 | Acceptée (Sara, 2026-11-23) | ContractNLI est segmenté à chaque saut de ligne, avec 16 hypothèses sur 17 et des négatifs pris dans les NDA. |
| D-010 | Base de données : PostgreSQL + pgvector dans Docker | 2026-11-23 | Acceptée (Sara, 2026-11-23) | Les huit choix de stockage proposés (schéma, Docker, pgvector) sont retenus tels quels. |
| D-011 | Données d'entraînement de F2 : texte CUAD ou segments PDF ? | 2026-11-23 | Acceptée (Sara, 2026-11-23) | F2 est entraînée sur les segments PDF par blocs, sans fusion des fragments courts. |
| D-012 | Modèle Transformer pour F2 et ses réglages | 2026-11-23 | Acceptée (Sara, 2026-11-23) | On utilise Legal-BERT small, avec un poids des positifs atténué (racine) pour CUAD, et TF-IDF reste la référence ; la précision minimale du critère est restée proposée. |
| D-013 | Combiner CUAD et ContractNLI pour F2 : un modèle ou deux ? | 2026-11-23 | Acceptée (Sara, 2026-11-23) | On garde deux modèles séparés : trois familles CUAD d'un côté, la confidentialité ContractNLI de l'autre. |
| D-014 | Méthode de F4 (NLI sur ContractNLI) | 2026-11-23 | Acceptée (Sara, 2026-11-23) | Le NLI classe des paires (hypothèse, phrase) puis agrège la décision par document, avec des seuils 0,85 et 0,95 réglés sur le dev. |
| D-015 | Modèle d'embeddings et recherche hybride (F5) | 2026-11-23 | Acceptée (Sara, 2026-11-23) | Les embeddings sont bge-small-en-v1.5, combinés à une recherche par les mots dans PostgreSQL. |
| D-016 | LLM local pour la réponse générative de F5 | 2026-11-23 | Acceptée (Sara, 2026-11-23) | Le LLM est qwen3-vl:8b via Ollama, et son nom est un simple paramètre de configuration. |
| D-017 | Réglages de F5 : critère d'abstention et graphe RAG | 2026-11-23 | Acceptée (Sara, 2026-11-24) | Le critère retenu est l'exactitude équilibrée, choisi sur la validation après l'échec de l'exactitude simple, avec un graphe RAG qui vérifie ses citations. |
| D-018 | Protocole de F3 (paires, annotation, kappa) et règle d'alerte v1 | 2026-11-24 | Acceptée (Sara, 2026-11-24) | 47 paires sont annotées séparément par les deux membres, avec mesure du kappa ; la règle v1 est figée, et F3 deviendrait expérimentale si elle est faible. |
| D-019 | Seuil de la confidentialité et architecture de F6 | 2026-11-24 | Acceptée (Sara, 2026-11-24) | Le seuil de confidentialité est fixé à 0,95, par exception explicite au critère de D-012 (domaine NDA différent des contrats commerciaux). |
| D-020 | Grille d'annotation F3 alignée sur les trois étiquettes | 2026-11-25 | Acceptée (Sara, 2026-11-25) | La grille F3 a trois étiquettes : potentiellement incompatible, compatible, information insuffisante. |
| D-021 | Cahier des charges de référence | 2026-11-25 | **En attente de l'encadrant** | Il reste à choisir entre le cahier ContractGuardian et le cahier technique « 360 » ; en attendant, la comparaison V1/V2 a été faite par précaution. |
| D-022 | LLM de référence de F5 et vérification NLI dans le graphe RAG | 2026-11-26 | Acceptée (Sara, 2026-11-26) | Le LLM de référence est qwen3-vl:8b-instruct (8,1 s par question), et le graphe RAG vérifie ses réponses par NLI. |
| D-023 | Corpus documentaire explicatif : sources | 2026-11-26 | Acceptée (Sara, 2026-11-26) | Le corpus compte 18 sources ouvertes (les sources 19 et 20 sont retirées), avec l'attribution affichée dans les réponses. |
| D-024 | Vrai BM25 pour la recherche par les mots (F5) | 2026-11-26 | Acceptée (Sara, 2026-11-26) | L'hybride BM25 + embeddings devient la recherche par défaut, et le seuil extractif est re-réglé sur le train. |
| D-025 | Seuil d'abstention du RAG par courbe couverture / erreur | 2026-11-26 | Acceptée (Sara, 2026-11-26) | Le critère A (exactitude équilibrée maximale sur 200 questions du train) donne un seuil NLI de 0,85. |
| D-026 | Mesure de la fidélité des réponses du RAG | 2026-11-26 | Acceptée (Sara, 2026-11-26) | La fidélité est mesurée à trois niveaux : référence humaine sur 50 réponses, contrôle automatique des éléments critiques et score NLI indicatif. |
| D-027 | Place du corpus explicatif dans l'application | 2026-11-27 | Acceptée (Sara, 2026-11-30) | Il y a deux modes séparés : « Question sur le contrat » (le contrat est la seule preuve) et « Expliquer un terme ». |
| D-028 | Section, statut d'extraction et rectangles des segments | 2026-11-30 | Acceptée (Sara, 2026-11-30) | Chaque segment garde sa section, le statut d'extraction de sa page et ses rectangles pour le surlignage. |
| D-029 | Baseline BM25 pour F2 | 2026-11-30 | Acceptée (Sara, 2026-11-30) | Une baseline BM25 d'extraction est ajoutée, comme le demande le cahier des charges, et comparée sur la validation. |
| D-030 | Calibration des scores de F2 et du NLI | 2026-11-30 | Acceptée (Sara, 2026-11-30) | Une calibration de Platt donne la certitude affichée ; elle sert à l'affichage et ne change aucune décision. |
| D-031 | Gel des modèles et des seuils avant l'ouverture du test | 2026-11-30 | Acceptée et déclarée (Sara, 2026-11-30) | Modèles (empreintes SHA-256), seuils et RAG sont figés, et `tests/test_gel.py` le vérifie. |
| D-032 | Choix techniques de l'application | 2026-11-30 | Acceptée (Sara, 2026-11-30) | Les choix techniques de l'application sont faits sans toucher aux modèles ; le seuil V1/V2 (0,6) est fixé à la main et non évalué. |
| D-033 | Décision écrite d'ouverture des jeux de test | 2026-11-30 | Signée (Sara Hajdaoui, 2026-11-30) | Le test est évalué une seule fois, avec un protocole unique et des verrous dans le code. |
| D-034 | Corpus personnel de contrats publics hors CUAD | 2026-11-30 | Acceptée (Sara, 2026-11-30) | Dix contrats EDGAR hors CUAD servent à la démonstration et à la recette, jamais à l'entraînement. |
| D-035 | Choix de l'interface | 2026-11-30 | Acceptée (Sara, 2026-11-30) | L'interface suit la direction visuelle A et ses outils ; les libellés de certitude (60 % et 30 %) restent à confirmer. |
| D-036 | Sessions par profil d'utilisateur | 2026-12-15 | Acceptée (Sara, 2026-12-15) | Trois rôles (analyste, relecteur, administrateur), des mots de passe argon2id, des droits vérifiés sur chaque route et des revues tracées. |
| D-037 | Métriques par fonctionnalité dans le tableau de bord | 2026-12-20 | Acceptée (Sara, 2026-12-20) | Une page F1 à F7 suit le référentiel de l'encadrant ; ce qui est calculé après coup est descriptif et signalé. |

**Bilan** : 37 décisions, dont 36 acceptées (D-033 signée) et une en attente de l'encadrant (D-021).
