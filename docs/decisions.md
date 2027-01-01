# Registre des décisions

Chaque choix technique important est noté ici, pour garder une trace de **pourquoi**
le projet est fait ainsi.

**Statuts possibles** : `Proposée` → `Acceptée` ou `Rejetée` ; plus tard éventuellement
`Remplacée par D-XXX`.

---

## Modèle

```markdown
## D-XXX — Titre

- **Date** : AAAA-MM-JJ
- **Statut** : Proposée | Acceptée | Rejetée | Remplacée par D-XXX

### Contexte
Quel problème se pose, quelles contraintes.

### Options envisagées
1. Option A : avantages / inconvénients
2. Option B : avantages / inconvénients

### Décision
L'option retenue.

### Raisons
Pourquoi cette option plutôt que les autres.

### Conséquences
Ce que ça implique pour la suite (code, données, évaluation).
```

---

## D-001 — Le segment comme unité de base

- **Date** : 2026-11-15
- **Statut** : **Acceptée (Sara, 2026-11-22), à présenter à l'encadrant**. Déjà mise en œuvre :
  segmentation v1 (`src/cg/ingestion/segmentation.py`), traçabilité testée sur 79 510 segments.

### Contexte
Toutes les fonctionnalités (extraction, comparaison, NLI, RAG) travaillent sur des morceaux
de contrat. Une règle absolue impose que **toute sortie référence sa provenance**
(page, positions). Il faut donc une unité commune.

### Options envisagées
1. **Le document entier** : simple, mais impossible de citer un passage précis, et trop
   long pour les modèles Transformer (limite de tokens).
2. **La page** : provenance facile, mais une clause peut être coupée entre deux pages,
   et une page contient souvent plusieurs clauses.
3. **Le segment** (paragraphe ou clause, avec page et positions de début et de fin) :
   assez précis pour citer, assez court pour les modèles.

### Décision
Option 3 : **le segment** est l'unité de base de tout le projet.

### Raisons
- Il permet la citation exacte exigée par la règle de traçabilité.
- Sa taille est adaptée aux modèles et à la recherche vectorielle.
- Toutes les fonctionnalités partagent la même structure : moins de conversions, moins d'erreurs.

### Conséquences
- F1 doit produire des segments fiables, avec page et positions.
- La base PostgreSQL stocke les segments ; les résultats (clauses, incohérences, réponses)
  pointent vers un ou plusieurs segments.
- La règle de découpage v1 (lignes vides, plafond de 1 500 caractères) est documentée dans
  `src/cg/ingestion/README.md` ; une v2 éventuelle sera décidée sur la validation.

---

## D-002 — La famille « confidentialité » est absente de CUAD

- **Date** : 2026-11-15
- **Statut** : **Acceptée (Sara, 2026-11-22), à présenter à l'encadrant**

### Contexte
Le projet doit extraire quatre familles de clauses : durée, résiliation, responsabilité,
confidentialité. CUAD couvre les trois premières (par exemple *Expiration Date*,
*Renewal Term*, *Termination For Convenience*, *Cap On Liability*, *Uncapped Liability*),
mais **n'a pas de catégorie dédiée à la confidentialité**. Les données synthétiques
sont interdites pour l'entraînement.

### Options envisagées
1. **S'appuyer sur ContractNLI** : ce jeu porte sur des accords de confidentialité (NDA)
   et annote des passages comme preuves. Il faut vérifier si ces annotations peuvent servir
   à l'extraction.
2. **Annoter à la main** des clauses de confidentialité sur des contrats réels
   (par exemple ceux de CUAD), avec un guide d'annotation, et si possible les deux membres
   du binôme pour mesurer l'accord entre annotateurs.
3. **Retirer la confidentialité** du périmètre de F2 (extraction), et ne la traiter
   que via F4/F5.

### Décision
**Option 1, complétée par une baseline par mots-clés** :
- **ContractNLI** est la source de **données réelles** pour la famille confidentialité (règle 3 :
  pas de données synthétiques). On réutilise ses **passages d'évidence** comme passages annotés.
- Une **baseline par mots-clés** pour la confidentialité, construite comme celle des trois autres
  familles (D-006). Elle sert de **point de comparaison** et de **solution de secours** si les
  annotations de ContractNLI ne peuvent pas être adaptées à l'extraction.

### Raisons
- ContractNLI annote des accords de confidentialité (NDA) réels, avec des passages d'évidence :
  c'est la seule source réelle et autorisée (règle 3) déjà annotée pour ce sujet.
- Il sert aussi à F4 (NLI) : un seul jeu à télécharger, documenter et comprendre pour deux
  fonctionnalités.
- La baseline par mots-clés est peu coûteuse, et elle garantit un résultat pour la quatrième
  famille même si l'adaptation de ContractNLI échoue.

### Conséquences
1. **Téléchargement de ContractNLI**, depuis sa source officielle, dans `data/raw/contractnli/`
   (non versionné) : version, licence (à vérifier au téléchargement), empreinte et limites
   documentées dans `docs/data_provenance.md`, comme pour CUAD.
2. **Vérifier l'adaptation des passages d'évidence en segments étiquetés**, avant tout entraînement :
   - comprendre le format : passages d'évidence rattachés à des hypothèses ; positions dans le texte ;
   - segmenter les documents avec la règle v1 (D-001) et projeter les passages d'évidence avec la
     même règle de chevauchement que CUAD, puis le **tester** (traçabilité, comme pour CUAD) ;
   - **risque principal** : dans un NDA, presque tout le texte porte sur la confidentialité ;
     décider quelles hypothèses comptent pour la famille, et d'où viennent les **exemples
     négatifs** (segments non annotés des NDA ? contrats CUAD, au risque d'y trouver des clauses
     de confidentialité non annotées ?). Ce choix fera l'objet d'une décision dédiée (**D-009**).
   - si l'adaptation n'est pas fiable, on le documente et on s'appuie sur la baseline par mots-clés.
3. **Découpage** : respecter le découpage train / dev / test **propre à ContractNLI** s'il en a un
   (règle 2), sinon un découpage par document, fixé et versionné comme pour CUAD (D-004, D-005).
4. **Baseline par mots-clés** : liste écrite à la main et justifiée, **figée avant toute
   évaluation**, jamais modifiée après avoir vu les résultats (comme `mots_cles.py`).
5. **Présentation** : les résultats de la famille confidentialité seront présentés **à part**
   (données d'une autre source, NDA uniquement) et non comparés directement aux trois autres familles.

---

## D-003 — Versionner les annotations, sans le texte des contrats

- **Date** : 2026-11-15
- **Statut** : Acceptée

### Contexte
La règle absolue 5 interdit de commiter des données. Or le binôme va produire ses propres
annotations humaines sur des contrats réels. Ces annotations sont un **livrable du projet**,
et Sara et Ilyas doivent se les **partager pour mesurer leur accord** (accord inter-annotateurs).
Le dépôt est public, et les contrats peuvent être soumis à licence ou confidentiels.

### Options envisagées
1. **Ignorer `data/annotations/`** comme les autres données : la règle 5 est respectée
   sans exception, mais le partage dans le binôme et la conservation du livrable deviennent
   compliqués (échange de fichiers à la main, risque de versions divergentes).
2. **Versionner les annotations complètes** (avec le texte annoté) : simple, mais cela
   publierait des extraits de contrats.
3. **Versionner des annotations par références uniquement** : chaque annotation pointe
   vers le texte sans le recopier.

### Décision
Option 3. `data/annotations/` est versionné. Une annotation contient **uniquement** :
- l'identifiant du contrat (CUAD) ou du document ;
- les positions de début et de fin ;
- l'étiquette ;
- l'annotateur ;
- la date.

Elle ne contient **jamais le texte du contrat**.

### Raisons
- Les annotations sont notre travail et un livrable : elles doivent être historisées et partagées.
- Git garde l'historique de chaque annotation (qui, quand, quelle modification).
- Les références suffisent pour retrouver le texte à partir des données sources, sans les publier.
- C'est cohérent avec la règle de traçabilité : une annotation, comme une sortie, désigne un
  segment par sa provenance.

### Conséquences
- Règles du projet : exception ajoutée à la règle 5, limitée à `data/annotations/`.
- Le format des fichiers d'annotation reste à définir (CSV ou JSONL), avec un schéma documenté.
- Les positions doivent être **reproductibles** : préciser par rapport à quel texte elles sont
  calculées (texte fourni par CUAD, ou texte extrait d'une page par PyMuPDF, avec sa version).
- Prévoir un test automatique qui vérifie qu'aucun fichier de `data/annotations/` ne contient
  de champ de texte.
- L'annotateur est désigné par son identifiant GitHub, pas par une donnée personnelle.

---

## D-004 — Découpage entraînement / validation / test de CUAD

- **Date** : 2026-11-22
- **Statut** : **Acceptée (Sara, 2026-11-22), à présenter à l'encadrant** (option 1)

### Contexte
Avant tout entraînement (F2), il faut fixer quels contrats servent à **entraîner**, à **régler**
(validation : hyperparamètres, seuils, choix de modèle) et à **évaluer une seule fois** (test).
La règle absolue 2 interdit d'utiliser le test pour régler quoi que ce soit.

Ce que l'exploration (`notebooks/01_exploration_cuad.ipynb`) et les sources nous apprennent :
- **510 contrats**, un seul texte par contrat ; le découpage doit se faire **par contrat**, jamais
  par passage. Sinon, des passages d'un même contrat seraient à la fois en entraînement et en
  test (fuite de données).
- **Découpage officiel** : l'article utilise 80 % / 20 % des contrats, tiré au hasard. Le zip
  Zenodo ne le contient pas. Le dépôt GitHub `TheAtticusProject/cuad` contient un `data.zip`
  (18 Mo) ; son script `run.sh` entraîne sur `data/train_separate_questions.json` et évalue sur
  `data/test.json`. **Il n'y a pas de jeu de validation officiel.** Le contenu exact de
  `data.zip` n'a pas encore été téléchargé ni vérifié.
- **Catégories rares** parmi les nôtres : *Uncapped Liability* et *Notice Period To Terminate
  Renewal* n'apparaissent que dans 111 contrats. Un test de 102 contrats en contiendrait environ 22 :
  les mesures par catégorie seront peu précises.
- **25 types de contrats**, de 3 à 34 contrats par type.

### Options envisagées
1. **Reprendre le découpage officiel** (`test.json` du dépôt GitHub) comme test, puis découper le
   train officiel en entraînement + validation (par exemple 85 % / 15 % des contrats, tirage fixé).
   - ➕ Même **jeu de test** que l'article et les autres travaux sur CUAD (mais voir la limite
     de comparabilité dans « Décision »).
   - ➕ Le test est fixé par d'autres : impossible de le « choisir » à notre avantage.
   - ➖ Il faut télécharger et vérifier `data.zip` (téléchargement à documenter dans
     `data_provenance.md`) et retrouver la liste des titres de chaque partie.
   - ➖ Le test officiel n'est peut-être pas équilibré pour nos 9 catégories.
2. **Notre propre découpage aléatoire par contrat** (par exemple 70 / 15 / 15), avec une graine
   fixée, et la liste des titres de chaque partie versionnée (des titres, pas de texte).
   - ➕ Simple, entièrement sous notre contrôle, documenté.
   - ➖ Résultats **non comparables** directement à l'article.
   - ➖ Le hasard peut laisser trop peu d'exemples d'une catégorie rare dans un jeu.
3. **Notre propre découpage stratifié par contrat** : même chose que l'option 2, en équilibrant
   la présence de nos 9 catégories (et/ou le type de contrat) entre les trois jeux.
   - ➕ Chaque jeu contient assez d'exemples de chaque catégorie : mesures plus stables.
   - ➖ Plus complexe à expliquer et à implémenter (un contrat a plusieurs catégories à la fois).
   - ➖ Pas comparable à l'article non plus.
4. **Validation croisée par contrat** (k plis) sur la partie entraînement, avec un test fixe
   (officiel ou le nôtre) mis de côté.
   - ➕ Utilise mieux les 510 contrats pour le réglage ; mesure aussi la variabilité.
   - ➖ k fois plus d'entraînements : coûteux pour un Transformer sur une machine personnelle
     (règle 4 : pas de service payant).

### Décision
**Option 1** :
- **Test** : les contrats du `test.json` officiel de CUAD (dépôt GitHub `TheAtticusProject/cuad`,
  `data.zip`), sans modification.
- **Entraînement + validation** : les contrats du train officiel, découpés **par contrat** en
  **85 % entraînement / 15 % validation** (dans la fourchette 10–15 % fixée par Sara ; on prend le
  haut de la fourchette pour avoir plus d'exemples de validation des catégories rares).
- **Tirage de la validation** : aléatoire, avec une **graine fixée à l'avance : 42**, notée ici
  avant le tirage.
- **Contrôle** : on vérifie que nos 9 catégories sont présentes dans **chacun** des trois jeux.
  Si une catégorie manquait, on **ne change pas de graine en silence** : on le note ici et on
  décide ensemble (par exemple passer à un tirage stratifié).

**Résultat du tirage (2026-11-22)** : train 347 contrats, validation 61, test 102 ; partition des
510 contrats vérifiée. Nos 9 catégories sont présentes dans chaque jeu (minimum : 13 contrats
*Uncapped Liability* dans le test, 14 *Notice Period To Terminate Renewal* en validation). Aucun
nouveau tirage n'a été nécessaire. Fichier : `data/splits/cuad_v1_splits.json` (voir D-005).

**Limite de comparabilité** : notre tâche n'est **pas** celle de l'article. L'article évalue un
modèle de questions-réponses qui doit retrouver les passages exacts, sur les 41 catégories, avec des
métriques propres (AUPR, précision à 80 % de rappel…). Nous classerons des **segments** (D-001) par
**famille**, sur 9 catégories seulement. Même avec le même jeu de test, **nos chiffres ne seront
pas directement comparables** à ceux de l'article ; on le dira à chaque présentation de résultats.

### Raisons
- Le test est fixé par les auteurs de CUAD, avant nous : il est impossible de le « choisir » à
  notre avantage, ce qui protège la règle 2.
- Le jeu de test est **le même** que celui des travaux publiés : utile pour situer nos résultats,
  même si les chiffres ne se comparent pas directement.
- Une validation tirée du train donne un jeu pour régler les modèles **sans toucher au test**.
- Plus simple qu'un découpage stratifié ou qu'une validation croisée, et moins coûteux en calcul.

### Conséquences (quelle que soit l'option)
- Le découpage se fait **par contrat** et est **enregistré dans un fichier** (liste des titres
  par jeu), versionné ; il ne contient aucun texte de contrat.
- Le jeu de test n'est **ouvert qu'une fois**, pour l'évaluation finale (règle 2). Les explorations
  déjà faites portent sur tout CUAD mais sont descriptives : elles n'ont réglé aucun modèle.
- Les catégories rares seront présentées avec leur nombre d'exemples de test, pour rappeler
  l'incertitude des mesures.
- Nos futures annotations humaines (D-002, D-003) devront respecter le même découpage si elles
  portent sur des contrats CUAD.

---

## D-005 — Où stocker le fichier des splits, et faut-il le commiter ?

- **Date** : 2026-11-22
- **Statut** : **Acceptée** (validée par Sara le 2026-11-22)

### Contexte
Le fichier des splits (D-004) liste, pour chaque jeu, les **titres** des contrats CUAD
(`train`, `val`, `test`), avec la source, la graine et la date. Il ne contient **aucun texte de
contrat** (40 Ko). Pour la reproductibilité, Sara, Ilyas et l'encadrant doivent utiliser
**exactement** les mêmes jeux : si chacun régénère le fichier, une différence de version de
Python ou de code pourrait changer le tirage sans qu'on s'en aperçoive.

La règle absolue 5 interdit de commiter des données, avec une seule exception : `data/annotations/`
(D-003, références sans texte).

### Options envisagées
1. **Ne pas commiter** (fichier dans `data/processed/`, régénéré par chacun).
   - ➕ Aucune question vis-à-vis de la règle 5.
   - ➖ Reproductibilité fragile ; impossible de prouver quels contrats étaient dans le test.
2. **Commiter `data/splits/cuad_v1_splits.json`** et étendre l'exception de la règle 5 à
   `data/splits/`, aux mêmes conditions que D-003 (identifiants seulement, jamais de texte).
   - ➕ Un seul découpage de référence, historisé par Git : on peut montrer à l'encadrant que le
     test a été fixé **avant** le premier entraînement (date du commit).
   - ➕ Les titres sont des identifiants publics de CUAD, comme ceux déjà prévus par D-003.
   - ➖ Il faut modifier la règle 5 et vérifier avant chaque commit qu'aucun texte
     n'est présent.
3. **Commiter seulement la recette** (graine + proportion + empreinte du fichier), pas les titres.
   - ➕ Pas de liste de titres dans le dépôt.
   - ➖ On ne voit pas les jeux sans relancer le script ; une empreinte différente dit qu'il y a un
     problème, pas lequel.

### Décision
**Option 2.** Emplacement : `data/splits/cuad_v1_splits.json` (déjà non ignoré par `.gitignore`,
qui n'ignore que `data/raw/*` et `data/processed/*`). Si Sara l'accepte : ajouter `data/splits/` à
l'exception de la règle 5, au même titre que `data/annotations/`.

**Option 2, validée par Sara.** La règle 5 est mise à jour : `data/splits/` est la seconde exception, aux mêmes conditions que `data/annotations/` (identifiants seulement, jamais de texte). Le fichier est commité le 2026-11-22, avant tout entraînement.

### Conséquences
- Toute nouvelle version du découpage = nouveau fichier (`cuad_v2_splits.json`) et nouvelle
  décision ; on ne modifie jamais un fichier de splits déjà utilisé pour entraîner.
- Prévoir un test qui vérifie que les fichiers de `data/splits/` ne contiennent que des titres.

---

## D-006 — Protocole des baselines d'extraction (F2) et ordre du planning

- **Date** : 2026-11-22
- **Statut** : **Acceptée, confirmée par Sara le 2026-11-22**, à présenter à l'encadrant

### Contexte
Les données de l'étape 1 sont prêtes (splits D-004, segments v1). Il faut un point de comparaison
pour F2 et un protocole d'évaluation qui respecte la règle 2, avec un fort déséquilibre
(≈ 97 % de segments sans famille).

### Décision
1. **Ordre du planning** : la baseline d'extraction (étape 3) passe **avant** l'ingestion PDF et
   la base de données (étape 2). Raisons : données prêtes, résultat chiffré rapide, validation de
   la chaîne de bout en bout ; l'étape 2 commencera par vérifier sur quelques PDF du **train** que
   les segments PyMuPDF ressemblent aux segments CUAD.
2. **Tâche** : multi-étiquette, un classifieur oui / non par famille (durée, résiliation,
   responsabilité).
3. **Métriques** : précision, rappel, F1 par famille et macro-F1 ; **jamais l'exactitude globale**.
4. **Baseline 1 (mots-clés)** : liste écrite à la main depuis les définitions CUAD, **figée avant
   toute évaluation**.
5. **Baseline 2** : TF-IDF (`sublinear_tf`, `min_df=2`) + régression logistique
   `class_weight="balanced"` ; grille fixée à l'avance : n-grammes {1, 2} × C {0,1 ; 1 ; 10} ;
   seuil par famille de 0,05 à 0,95 ; tout est choisi par F1 **sur la validation**.
6. **Test fermé** : `charger_segments` refuse le test sans `ouvrir_test=True`.
7. **Suivi** : un run MLflow par baseline (base locale `mlflow.db`, non commitée).

### Raisons
- Une baseline simple dit si un modèle plus coûteux (Transformer) apporte vraiment quelque chose.
- Figer mots-clés et grille avant de voir les résultats évite de « régler à la main » sur la
  validation au-delà de ce qui est prévu.

### Conséquences
- Les métriques de validation sont **optimistes** (seuils réglés dessus) ; le chiffre de référence
  viendra du test, ouvert une seule fois à la fin de F2.
- Résultat 2026-11-22 : C = 10 (bord de la grille) retenu pour les 3 familles ; élargir la grille
  serait une nouvelle expérience, notée comme telle.

---

## D-007 — Méthode d'alignement des annotations CUAD sur le texte PDF (PyMuPDF)

- **Date** : 2026-11-23
- **Statut** : **Acceptée (Sara, 2026-11-23)**, à présenter à l'encadrant

### Contexte
Les positions des annotations CUAD portent sur le texte `context` de CUAD, pas sur le texte que
PyMuPDF extrait des PDF (limite 3 de `data_provenance.md`). Pour entraîner ou évaluer sur des
segments PDF avec leur page (règle 1), il faut retrouver chaque passage annoté dans le texte
PyMuPDF. Mesures sur les **347 contrats du train** (voir `docs/analyses/verification_pdf_pymupdf.md`).

### Options envisagées
1. **Correspondance exacte, normalisation des espaces seulement** : 70,7 % des annotations de nos
   9 catégories retrouvées.
   - ➕ La plus simple. ➖ Rate près d'un tiers des annotations (guillemets typographiques du PDF).
2. **Correspondance exacte, normalisation étendue** (espaces, minuscules, guillemets et tirets
   unifiés, ligatures, césures) : **98,3 %** (2 230 / 2 269) ; 99,3 % sur les 41 catégories.
   - ➕ Aucune position inventée : un passage est retrouvé tel quel, ou pas du tout.
   - ➕ Simple à expliquer et à tester ; ~0,1 s par contrat.
   - ➖ 1,7 % d'annotations perdues (39), dont des défauts du texte CUAD lui-même.
3. **Option 2 + repli approximatif** (recherche de la zone la plus ressemblante, par exemple avec
   `difflib`) pour les annotations restantes.
   - ➕ Récupérerait une partie des 1,7 %.
   - ➖ Risque de positions **fausses** (une zone qui ressemble n'est pas forcément la bonne), donc
     risque pour la traçabilité ; plus complexe ; il faudrait un seuil de ressemblance à régler.
4. **Ne pas aligner** : entraîner et évaluer uniquement sur le texte CUAD ; les PDF ne servent que
   dans l'application.
   - ➕ Aucun travail d'alignement.
   - ➖ Aucune mesure des modèles sur de vrais segments PDF, alors que c'est ce que verra l'application.

### Proposition retenue
**Option 2.** Les annotations non retrouvées sont **comptées, listées (références seulement) et
exclues**, jamais placées approximativement. Le taux d'alignement est recalculé et affiché à
chaque préparation de données. L'option 3 pourra être réexaminée si le taux baisse sur d'autres
données.

### Décision
**Option 2** (Sara, 2026-11-23) : correspondance **exacte** après **normalisation étendue**. Les
annotations non retrouvées sont **comptées, listées par référence et exclues**, jamais placées
approximativement.

### Raisons
- 98,3 % des annotations de nos 9 catégories retrouvées sur le train, sans aucune position inventée.
- Pour la règle de traçabilité, une position fausse est pire qu'une annotation manquante.

### Conséquences
- `cg.ingestion.alignement` (niveau `"etendue"`) devient la méthode de référence ; ses tests
  font partie de la suite.
- Toute préparation de données à partir des PDF affiche le taux d'alignement et liste les
  annotations exclues (références seulement : titre, catégorie, positions CUAD).
- **Point lié** : la segmentation v1 sur le texte PDF produit une queue de segments coupés au
  plafond (18,8 % contre 6,6 % pour CUAD sur train + validation ; l'échantillon de 10 contrats
  avait exagéré l'écart). Voir **D-008**.
- Les pages sans texte (46 dans le train, aucun contrat entièrement scanné) sont signalées ; l'OCR
  reste hors périmètre.

---

## D-008 — Segmentation des PDF : texte brut (v1) ou blocs PyMuPDF

- **Date** : 2026-11-23
- **Statut** : **Acceptée (Sara, 2026-11-23)**, à présenter à l'encadrant

### Contexte
La baseline (D-006) a été entraînée sur des segments du **texte CUAD**. L'application segmentera
des **PDF** lus par PyMuPDF (D-007 pour l'alignement des annotations). Les segments doivent rester
traçables (page, positions) et ressembler le plus possible à ce que le modèle a appris.

Mesures sur les **408 contrats de train + validation** (test fermé), avec
`evaluation/comparer_segmentation_pdf.py` ; même règle de segmentation v1 (lignes vides, plafond
1 500 caractères) et même règle d'étiquetage (chevauchement ≥ min(20, longueur)) :

| | CUAD (référence) | PDF « texte » (v1 sur le texte brut) | PDF « blocs » (v1 sur les blocs PyMuPDF) |
|---|---|---|---|
| Segments | 66 253 | 44 996 | 96 244 |
| Longueur médiane | 153 | 148 | **83** |
| 90 % des segments sous | 1 008 | 1 455 | **647** |
| Segments < 20 caractères | 14,7 % | 27,0 % | 24,6 % |
| Segments ≥ 1 400 caractères (au plafond) | 6,6 % | **18,8 %** | **2,0 %** |
| Traçabilité (texte exact + segment dans sa page) | — | 100 % | 100 % |
| Annotations (nos 9) alignées (D-007) | — | 98,2 % | 98,2 % |
| … projetées sur ≥ 1 segment | — | 98,2 % | 98,2 % |
| … **entières dans un seul segment** | — | 89,1 % | **92,0 %** |
| Segments positifs : durée / résiliation / responsabilité | 1,40 / 0,91 / 0,84 % | 1,94 / 1,23 / 1,23 % | 0,95 / 0,64 / 0,66 % |

### Options envisagées
1. **v1 sur le texte brut PyMuPDF** (mode `"texte"`).
   - ➕ Médiane proche de CUAD ; moins de segments.
   - ➖ Près d'un segment sur cinq coupé au plafond : des clauses mélangées, coupées au hasard
     (dans les contrats où PyMuPDF ne laisse pas de lignes vides).
2. **v1 sur les blocs PyMuPDF** (mode `"blocs"`, un bloc = un paragraphe visuel).
   - ➕ Presque plus de segments coupés au plafond (2 %) ; plus d'annotations tiennent dans un
     seul segment (92,0 %) ; la mise en page du PDF guide le découpage.
   - ➖ Segments plus courts que CUAD (médiane 83) et plus nombreux : encore plus de déséquilibre
     (≈ 1 % de positifs par famille) ; un paragraphe coupé en plusieurs blocs donne plusieurs segments.
3. **Blocs + fusion des fragments** (par exemple rattacher un bloc très court au bloc suivant de la
   même page) : *non mesurée* ; viserait les 25 % de segments de moins de 20 caractères (titres,
   numéros, lignes isolées). Plus de règles, donc plus à expliquer et à tester.

### Proposition retenue
**Option 2 (blocs)**, en gardant l'option 3 comme amélioration possible plus tard, à mesurer sur la
validation. Raisons : c'est la seule qui supprime presque tous les segments coupés au plafond ;
elle garde le plus d'annotations entières ; elle est aussi simple que l'option 1 (même code, un
paramètre `mode`).

### Décision
**Option 2** (Sara, 2026-11-23) : les PDF sont segmentés à partir des **blocs** PyMuPDF
(`extraire_pdf(..., mode="blocs")`, puis segmentation v1).

L'**option 3** (fusion des fragments très courts) sera testée **comme expérience** lors du
réentraînement de la baseline sur les segments PDF : son seuil sera réglé, et la comparaison faite,
**sur la validation uniquement**.

### Conséquences (quelle que soit l'option)
- **Aucune des deux segmentations PDF ne ressemble exactement aux segments CUAD.** Pour que le
  modèle apprenne sur ce qu'il verra dans l'application, il faudra **préparer les données
  d'entraînement à partir des PDF** (segments PDF + annotations alignées, D-007), puis
  **réentraîner et réévaluer la baseline** sur ces segments (validation seulement).
- Les segments PDF gardent leur page et leurs positions ; le test de traçabilité couvre les deux modes.

---

## D-010 — Base de données de l'application : PostgreSQL + pgvector dans Docker

- **Date** : 2026-11-23
- **Statut** : **Acceptée telle quelle (Sara, 2026-11-23)**, à présenter à l'encadrant

### Contexte
La stack prévoit PostgreSQL + pgvector, lancés avec Docker, pour la base de l'application :
contrats importés, segments avec provenance, résultats d'analyse, et plus tard vecteurs (F5).
C'est le « monde de l'application », distinct des données d'entraînement (`data/`).

### Choix proposés (chacun peut être changé)
1. **Image Docker figée** : `pgvector/pgvector:0.8.7-pg17` (PostgreSQL 17 + pgvector 0.8.7),
   pas `latest`. ➕ Même base pour tout le monde. ➖ Mise à jour = changement explicite du fichier.
2. **Accès local uniquement** : port publié sur `127.0.0.1:5432`, pas sur le réseau.
3. **Identifiants** : dans `.env` (jamais commité, mot de passe aléatoire), modèle sans vraie
   valeur dans `.env.example` (commité). Règle 5 respectée.
4. **Données persistantes** dans un volume Docker nommé (`cg_pgdata`) : elles survivent à
   `docker compose down` ; `docker compose down -v` les efface (action destructrice, à éviter).
5. **Schéma** (`db/init/001_schema.sql`) :
   - `contrats` : titre, source (`cuad` / `import`), nom et empreinte SHA-256 du fichier, mode
     d'extraction, **texte complet**, nombre de pages ;
   - `pages` : numéro, début, fin dans le texte complet ;
   - `segments` : page, début, fin, texte ; contraintes : `fin > debut`, page existante ;
   - `resultats` : rattachés à un segment (tâche, étiquette, score, modèle).
   Le texte complet est stocké pour que la traçabilité soit **vérifiable dans la base** :
   `substring(texte from debut + 1 for fin - debut) = texte du segment`.
6. **pgvector activé, sans colonne de vecteurs pour l'instant** : sa dimension dépend du modèle
   d'embeddings, qui sera choisi avec F5.
7. **Évolution du schéma** : fichiers SQL numérotés dans `db/init/` (exécutés à la création du
   volume). Pas d'outil de migration (Alembic) tant que le schéma est jeune ; à reconsidérer dès
   qu'une base contiendra des données à conserver.
8. **Accès depuis Python** : `psycopg` 3 (pilote officiel), requêtes SQL écrites à la main, **sans
   ORM** (SQLAlchemy) : plus simple à lire et à expliquer ; à reconsidérer avec l'API (F6).

### Alternatives écartées
- **SQLite** : plus simple, mais pas d'extension vectorielle prévue par la stack (pgvector) et
  différent de ce que l'application utilisera.
- **Image `latest`** : non reproductible.
- **Mot de passe dans `docker-compose.yml`** : il serait commité dans un dépôt public.

### Décision
**Les 8 choix ci-dessus sont acceptés tels quels** (Sara, 2026-11-23). L'implémentation provisoire devient l'implémentation de référence.

---

## D-011 — Données d'entraînement de F2 : segments du texte CUAD ou segments PDF ?

- **Date** : 2026-11-23
- **Statut** : **Acceptée (Sara, 2026-11-23)**, à présenter à l'encadrant

### Contexte
L'application segmentera des PDF par blocs (D-008). La baseline a été entraînée sur des segments
du texte CUAD. Comparaison sur la **validation** (test fermé), même protocole que D-006 : voir
`docs/analyses/baseline_segments_pdf_val.md`.

| Configuration | macro-F1 (mêmes segments PDF de validation) | macro rappel par annotation |
|---|---|---|
| entraîné sur CUAD, appliqué aux PDF | 0,643 | 0,719 |
| entraîné sur PDF blocs, sans fusion | 0,656 | 0,724 |
| entraîné sur PDF blocs, fusion 20 / 40 / 80 | (segments différents) | 0,720 / 0,720 / 0,723 |

Les écarts de rappel par annotation tiennent à 1 ou 2 annotations par famille : non significatifs.

### Options envisagées
1. **Garder l'entraînement sur le texte CUAD.** ➕ Rien à changer. ➖ Le modèle apprend sur des
   segments qui ne sont pas ceux de l'application ; F1 un peu plus bas (0,643).
2. **Entraîner sur les segments PDF blocs, sans fusion.** ➕ Mêmes segments à l'entraînement et
   dans l'application, avec la page (traçabilité) ; meilleur F1 sur les mêmes segments (0,656) ;
   aucune règle de plus. ➖ Dépend de l'alignement (1,8 % d'annotations exclues, D-007).
3. **Entraîner sur les segments PDF blocs, avec fusion** (seuil à choisir). ➕ Moins de fragments.
   ➖ Pas de gain mesurable sur le rappel par annotation ; une règle de plus à expliquer et à tester.

### Proposition retenue
**Option 2.** À résultats équivalents, c'est la plus cohérente avec l'application et la plus
simple. La fusion (option 3) n'est pas retenue pour l'instant ; la fonction `fusionner_fragments`
reste disponible et testée si un modèle Transformer en tirait profit.

### Décision
**Option 2** (Sara, 2026-11-23) : F2 est entraînée sur les **segments PDF par blocs, sans fusion** (`cuad_pdf_segments_fusion0.jsonl`), avec les annotations alignées selon D-007. La fusion des fragments n'est pas retenue pour la baseline.

---

## D-009 — Famille « confidentialité » : adapter ContractNLI et choisir les exemples négatifs

- **Date** : 2026-11-23
- **Statut** : **Acceptée (Sara, 2026-11-23)**, à présenter à l'encadrant

### Contexte
D-002 : ContractNLI est la source réelle de la famille confidentialité. Trois questions restent :
quelles hypothèses comptent, comment segmenter son texte, et **d'où viennent les négatifs**.
Mesures sur le **train** et le **dev** de ContractNLI et la **validation** CUAD (tests fermés),
avec la baseline par mots-clés **figée avant toute évaluation** (commit `e44cdf8`).

### Faits mesurés
- **Segmentation** (train ContractNLI) : le texte n'a **aucune ligne vide** (un paragraphe par
  ligne). v1 telle quelle : médiane 1 285 caractères, 31,6 % au plafond, 55 % de positifs.
  v1 **coupée à chaque saut de ligne** : médiane 132, 90 % sous 674, 2,0 % au plafond (proche des
  segments PDF par blocs : 83 / 647 / 2,0 %), 21,1 % de positifs ; 98,4 % des évidences entières
  dans un segment. Spans ContractNLI (phrases) : médiane 101.
- **Baseline par mots-clés**, dev, segmentation coupée aux lignes :

| Option de négatifs | Segments | Positifs | Précision | Rappel | F1 |
|---|---|---|---|---|---|
| A. NDA seulement (négatifs = segments sans évidence) | 2 872 | 18,3 % | 0,433 | 0,877 | **0,580** |
| B. Positifs NDA + négatifs = segments PDF val CUAD | 11 992 | 4,4 % | 0,313 | 0,877 | 0,462 |
| C. Tous les segments NDA + segments PDF val CUAD | 14 337 | 3,7 % | 0,222 | 0,877 | 0,355 |

- **Bruit dans CUAD** : 8,8 % des segments PDF de validation CUAD contiennent un mot-clé de
  confidentialité, dans **51 contrats sur 61**. Les contrats commerciaux ont presque tous une
  clause de confidentialité, que CUAD n'annote pas.

### Options envisagées (négatifs)
1. **A — négatifs pris dans les NDA** (segments sans évidence).
   - ➕ Étiquettes cohérentes : une seule source, un seul protocole d'annotation (ContractNLI).
   - ➖ Seulement des NDA ; un segment qui parle de confidentialité sans être évidence d'une des 16
     hypothèses est compté négatif (bruit modéré).
2. **B ou C — négatifs pris dans CUAD**.
   - ➕ Plus proche de l'application (contrats commerciaux variés).
   - ➖ **Faux négatifs certains** : de vraies clauses de confidentialité de CUAD seraient étiquetées
     « non » ; l'évaluation serait faussement pessimiste et un modèle apprendrait surtout à
     distinguer « NDA » de « contrat commercial ».
3. **D — annotation humaine** (D-003) d'un échantillon de segments CUAD pour la confidentialité,
   par Sara et Ilyas avec un guide, pour un jeu d'évaluation **propre** dans des contrats
   commerciaux. ➕ La seule mesure fiable dans le domaine de l'application. ➖ Du temps d'annotation.

### Proposition retenue
- **Hypothèses retenues** : les 16 hypothèses, **sans nda-18** (non-sollicitation).
- **Segmentation** : v1 **coupée à chaque saut de ligne** pour le texte de ContractNLI.
- **Négatifs** : **option A** pour l'entraînement et l'évaluation principale ; **option D** plus tard,
  comme jeu d'évaluation complémentaire dans des contrats commerciaux (à planifier avec l'encadrant).
- Ne pas utiliser CUAD comme réservoir de négatifs (B, C) tant qu'il n'est pas annoté pour la
  confidentialité.

### Décision
**Acceptée telle que proposée** (Sara, 2026-11-23) : segmentation de ContractNLI **coupée à chaque saut de ligne** ; **16 hypothèses sur 17** (nda-18 exclue) ; **négatifs pris dans les NDA** (option A). L'**option D** (annotation manuelle d'un échantillon CUAD par Sara et Ilyas, D-003) est **prévue plus tard**, comme jeu d'évaluation complémentaire.

---

## D-012 — Modèle Transformer pour F2 et ses réglages

- **Date** : 2026-11-23
- **Statut** : **Acceptée (Sara, 2026-11-23)**, à présenter à l'encadrant ; **valeur de la précision minimale du critère : proposée**

### Contexte
Après les baselines (D-006, D-011), F2 doit utiliser un modèle de langage préentraîné (stack :
PyTorch + Transformers), entraînable gratuitement sur le Mac de Sara (M4 Pro, 24 Go, puce
graphique MPS ; règle 4). Mesures : `docs/analyses/transformer_f2_val.md` (validation, tests fermés).

### Options envisagées (modèle)
1. **`nlpaueb/legal-bert-small-uncased`** (141 Mo, CC BY-SA 4.0) : BERT préentraîné sur des textes
   juridiques (dont des contrats EDGAR). ➕ Spécialisé, petit, ≈ 45 min pour 3 époques sur CUAD.
   ➖ Petit modèle ; contamination possible du préentraînement par des contrats EDGAR.
2. **`nlpaueb/legal-bert-base-uncased`** (440 Mo) : même famille, plus grand. ➕ Probablement
   meilleur. ➖ ≈ 3 fois plus long à entraîner.
3. **`microsoft/deberta-v3-small`** (286 Mo, MIT) : très bon en général, non spécialisé.

### Options envisagées (poids des positifs)
- Rapport négatifs / positifs (≈ 100 sur CUAD) : trop de fausses alertes (macro-F1 0,506).
- **Racine carrée du rapport** (≈ 10) : macro-F1 0,625, rappel par annotation 0,773.

### Proposition retenue
- **Modèle** : legal-bert-small (option 1), réglages fixes (5e-5, 3 époques, lots de 32,
  256 tokens, graine 0), **poids des positifs = racine carrée du rapport** pour CUAD.
- Pour la confidentialité, garder le poids = rapport (≈ 4) : F1 0,862, meilleur que TF-IDF.
- **Garder TF-IDF comme référence** : sur les 3 familles CUAD, les deux sont proches (F1 par
  segment 0,656 contre 0,625 ; rappel par annotation 0,724 contre 0,773).
- Plus tard, si le temps le permet (expériences sur la validation) : plus d'époques (le modèle
  progressait encore), legal-bert-base.
- **Le choix du modèle évalué une seule fois sur le test** sera une décision séparée, à la fin de F2.

### Décision
**Acceptée** (Sara, 2026-11-23) : Legal-BERT small ; poids des positifs **atténué** (racine) pour
CUAD, **normal** (rapport) pour la confidentialité ; **TF-IDF gardé comme référence**.

### Critère de sélection des modèles de F2 (fixé le 2026-11-23, avant toute ouverture du test)
- **Critère principal** (Sara) : **rappel par annotation**, sous contrainte d'une **précision
  minimale** (précision par segment) ; **macro-F1 affiché en complément**.
- **Valeur proposée : précision ≥ 0,50 pour chaque famille** (« au moins une alerte sur
  deux est juste »), valeur ronde et compréhensible, non ajustée sur un modèle. *À confirmer par Sara.*
- **Procédure** : pour chaque modèle candidat et chaque famille, le seuil est choisi **sur la
  validation** = le plus petit seuil (rappel maximal) dont la précision atteint le minimum ; un
  modèle est admissible si toutes ses familles l'atteignent ; on retient l'admissible au **meilleur
  rappel par annotation** (macro sur les familles).
- **Règle 2** : le critère **choisit le modèle sur la validation**. Le modèle retenu (et ses seuils)
  est figé, puis **lui seul** est évalué **une fois** sur le test ; le test ne sert jamais à
  départager.
- **Mesures (validation, `evaluation/critere_selection_f2.py`)**, 3 familles CUAD :

  | Précision min. | TF-IDF : rappel annot. (P macro, F1 macro) | Transformer atténué | Transformer poids fort |
  |---|---|---|---|
  | 0,40 | 0,842 (0,405 ; 0,520) | 0,842 (0,407 ; 0,524) | 0,621 |
  | **0,50** | **0,794** (0,502 ; 0,573) | 0,742 (0,506 ; 0,550) | non admissible |
  | 0,60 | **0,761** (0,607 ; 0,619) | 0,697 (0,602 ; 0,576) | non admissible |

- **Conséquence (si 0,50 est confirmé)** : pour les 3 familles CUAD, **TF-IDF** est retenu (le
  Transformer retrouve moins de clauses de résiliation à précision égale : 0,438 contre 0,640) ;
  pour la confidentialité, le critère reste à appliquer (Transformer : P 0,852, R 0,873).
- **Confirmation de Sara (2026-11-23)** : précision minimale **0,50 par famille**, à condition que
  la comparaison soit équitable (pour chaque modèle et chaque famille, seuil réglé sur la validation
  pour maximiser le **rappel par annotation** sous précision ≥ 0,50).
- **Calcul refait à la lettre** (`evaluation/critere_selection_f2_equitable.py`, validation) :
  mêmes seuils et mêmes chiffres que le premier calcul.

  | Famille (annotations) | TF-IDF : seuil, rappel annot. | Transformer atténué : seuil, rappel annot. |
  |---|---|---|
  | durée (208) | 0,30 ; 0,870 | 0,27 ; **0,909** |
  | résiliation (89) | 0,54 ; **0,640** | 0,84 ; 0,438 |
  | responsabilité (116) | 0,27 ; 0,871 | 0,34 ; **0,879** |
  | **macro** | **0,794** | 0,742 |

- **La condition posée par Sara (« TF-IDF meilleur pour les 3 familles ») n'est pas remplie** :
  TF-IDF gagne en résiliation et en moyenne ; le Transformer gagne en durée (≈ 8 clauses) et, de
  peu, en responsabilité (≈ 1 clause). **Choix final pour les 3 familles CUAD : en attente de
  Sara** (option 1 : TF-IDF partout ; option 2 : meilleur modèle par famille, rappel macro 0,809).
- **Choix final (Sara, 2026-11-23) : option 2, meilleur modèle par famille**, décidé **sur la
  validation, avant toute ouverture du test** :
  - **durée** : Transformer (poids atténué), seuil 0,27 ;
  - **résiliation** : TF-IDF (bigrammes, C = 10), seuil 0,54 ;
  - **responsabilité** : Transformer (poids atténué), seuil 0,34 ;
  - **confidentialité** : Transformer (D-013) ; seuil sous le même critère à fixer sur le dev avant le test.
- **Mises en garde (Sara)** : l'écart avec « TF-IDF partout » est **petit** (rappel par annotation
  macro 0,809 contre 0,794) ; choisir le meilleur modèle **famille par famille sur la validation**
  rend ce chiffre **optimiste** (on a pris le maximum de deux mesures bruitées) ; **seul le test,
  ouvert une seule fois** avec le modèle et les seuils ci-dessus figés, donnera le résultat de référence.

---

## D-013 — Combiner CUAD et ContractNLI pour F2 : un modèle ou deux ?

- **Date** : 2026-11-23
- **Statut** : **Acceptée (Sara, 2026-11-23)**, à présenter à l'encadrant

### Contexte
Les 3 familles viennent de CUAD (segments PDF, D-011) ; la confidentialité vient de ContractNLI
(D-009). Les segments CUAD n'ont **pas** d'étiquette de confidentialité (et en contiennent souvent,
non annotée) ; les NDA de ContractNLI n'ont **pas** d'étiquettes de durée, résiliation ou responsabilité.

### Options envisagées
1. **Deux modèles** : un modèle 3 familles (CUAD), un modèle confidentialité (ContractNLI).
   ➕ Chaque modèle n'apprend que sur des étiquettes connues ; simple à expliquer. ➖ Deux modèles
   à charger dans l'application.
2. **Un seul modèle à 4 sorties, perte masquée** : on ignore la perte d'une famille quand sa source
   ne l'annote pas. ➕ Un seul modèle. ➖ Plus complexe ; risque d'apprendre « NDA ou non » plutôt
   que la clause.
3. **Un seul modèle, étiquettes manquantes considérées négatives**. ➖ Faux négatifs certains
   (D-009) : à écarter.

### Proposition retenue
**Option 1** pour l'instant (implémentée et mesurée) ; l'option 2 pourra être testée plus tard
comme expérience, si charger deux modèles pose problème dans l'application.

### Décision
**Option 1** (Sara, 2026-11-23) : **deux modèles séparés** (3 familles CUAD ; confidentialité ContractNLI).

---

## D-014 — Méthode de F4 (NLI sur ContractNLI)

- **Date** : 2026-11-23
- **Statut** : **Acceptée (Sara, 2026-11-23)**, à présenter à l'encadrant

### Contexte
F4 : pour un contrat et une hypothèse, dire *Entailment*, *Contradiction* ou *NotMentioned* en
citant les évidences (traçabilité). Données : ContractNLI (D-002), 17 hypothèses (nda-18 incluse :
son exclusion, D-009, ne concernait que la famille confidentialité de F2). Mesures sur le **dev** :
`docs/analyses/nli_f4_dev.md`.

### Options envisagées
1. **Classe majoritaire par hypothèse** (baseline de l'article) : exactitude 0,681, macro-F1 0,633 ;
   aucune évidence.
2. **Paires (hypothèse, phrase) + agrégation au niveau du document** : exactitude 0,778,
   macro-F1 0,717, évidences F1 0,630. ➕ Chaque décision s'appuie sur des phrases citées, avec
   positions ; *NotMentioned* sert d'abstention. ➖ Ne voit qu'une phrase à la fois.
3. **Document entier (ou fenêtres de plusieurs phrases) par hypothèse** : pourrait mieux traiter
   les contradictions qui combinent plusieurs phrases. ➖ Plus long, plus de mémoire ; à tester plus tard.

### Proposition retenue
**Option 2**, avec : unité = phrase de ContractNLI ; Legal-BERT small (D-012) ; échantillonnage
d'entraînement fixé avant l'entraînement (évidences + 2 neutres, dont une difficile) ; seuils
réglés sur le dev (document 0,85 ; évidence 0,95) ; baseline majoritaire gardée comme référence.

### Décision
**Option 2** (Sara, 2026-11-23) : paires (hypothèse, phrase) + agrégation au niveau du document ; seuils réglés sur le dev (0,85 ; 0,95) ; baseline majoritaire en référence.

---

## D-015 — Modèle d'embeddings et recherche hybride (F5)

- **Date** : 2026-11-23
- **Statut** : **Acceptée (Sara, 2026-11-23)**, à présenter à l'encadrant

### Contexte
F5 doit retrouver, dans un contrat, les segments qui répondent à une question : par les **mots**
et par le **sens** (recherche hybride), avec la base PostgreSQL + pgvector (D-010).

### Options envisagées (modèle d'embeddings)
bge-small-en-v1.5 (133 Mo, MIT, 384 dim.) ; all-MiniLM-L6-v2 (90 Mo, Apache 2.0, un peu moins bon en
recherche de passages) ; e5-small-v2 (133 Mo, MIT, comparable) ; nomic-embed-text-v1.5 (546 Mo,
Apache 2.0, meilleur sur les textes longs mais 4 fois plus gros).

### Décision
- **Embeddings : `BAAI/bge-small-en-v1.5`** (vecteurs de 384 nombres, normalisés ; préfixe
  d'instruction pour les questions).
- **Recherche hybride dans PostgreSQL** (`db/init/002_recherche.sql`) : par les mots = texte intégral
  PostgreSQL (`tsvector`, racinisation anglaise, requête en « OU ») ; par le sens = distance cosinus
  pgvector (index HNSW) ; **fusion RRF** (1 / (60 + rang)). La recherche se fait **dans un contrat**.

### Raisons
Petit, libre, parmi les meilleurs de sa taille pour retrouver des passages ; tout reste dans la base
de l'application (pas de moteur de recherche en plus).

---

## D-016 — LLM local pour la réponse générative de F5

- **Date** : 2026-11-23
- **Statut** : **Acceptée (Sara, 2026-11-23)**, à présenter à l'encadrant

### Contexte
Le cahier des charges demande un RAG avec un **modèle de langage local ou ouvert**, orchestré avec
**LangGraph** (chercher → vérifier la preuve → répondre ou s'abstenir), sans service payant (règle 4).
Le réseau est lent (≈ 166 Ko/s mesurés le 2026-11-23) : télécharger 5 Go prendrait des heures.

### Options envisagées
`qwen3:8b` (5,2 Go, Apache 2.0, texte) ; `qwen3:4b` (2,5 Go, plus rapide, moins fiable) ;
`qwen3-vl:8b` (6,2 Go, Apache 2.0, texte + images, **déjà présent** sur le Mac).

### Décision
- **`qwen3-vl:8b`, via Ollama** (déjà présent : aucun téléchargement), pour avancer.
- **Le nom du modèle est un simple paramètre de configuration** (`CG_LLM_MODELE`, voir
  `src/cg/config.py`) : on pourra passer à `qwen3:8b` et **comparer les deux sur la même évaluation**.
- **`qwen3:8b` reste l'option cible** si le réseau permet de le télécharger.
- **Lien avec l'extension OCR** prévue au cahier des charges : Qwen-VL sait lire des **images**
  (pages scannées) ; ce même modèle pourra servir à l'extension OCR des PDF scannés (46 pages sans
  texte repérées dans le train, D-007), sans nouveau téléchargement.

### Conditions d'usage
Mode « réflexion » désactivé, température 0 (réponses reproductibles) ; le LLM ne voit que les
passages retrouvés ; chaque citation est vérifiée **mot pour mot** dans le segment cité, sinon
**abstention** (D-017 à venir pour le détail du graphe).

### Constat technique et correction (2026-11-24) — à valider par Sara
- `qwen3-vl:8b` est la variante **« thinking »** de Qwen3-VL : il **réfléchit toujours**, même avec
  `think: false` ou `/no_think` (3 essais). En **température 0**, sa réflexion **tourne en boucle**
  (2 048 tokens, 9 350 caractères, aucune réponse).
- **Correction** : réglages recommandés par Qwen pour ses modèles « thinking » — température 0,6,
  top_p 0,95, top_k 20, **graine fixe (0)** pour rester reproductible, jusqu'à 4 096 tokens
  (`cg.config`, variables `CG_LLM_*`). Essai : JSON valide, citation vérifiée, ≈ 73 s par question.
- **Conséquence** : l'évaluation sur 200 questions prendrait ≈ 4 h ; une **évaluation indicative sur
  20 questions** est faite ; la mesure de référence reste à faire avec **`qwen3:8b`** (cible), dont la
  réflexion peut être vraiment désactivée, quand le réseau le permettra (≈ 53 Ko/s le 2026-11-24).
- **Correction acceptée** (Sara, 2026-11-24) : réglages recommandés par Qwen (température 0,6,
  top_p 0,95, top_k 20, graine fixe 0) ; l'évaluation sur 20 questions est présentée comme
  **INDICATIVE**.

### Plan : passer à un modèle sans réflexion obligatoire (Sara, 2026-11-24)
- **Modèle** : `qwen3-vl:8b-instruct` (existe dans la bibliothèque Ollama, ≈ 6,2 Go ; fichier principal
  5,0 Go) : variante « instruct » de Qwen3-VL, **sans réflexion obligatoire**, et qui **garde la
  vision** (utile pour l'extension OCR du cahier des charges). Choisi plutôt que `qwen3:8b`.
- **Téléchargement lancé le 2026-11-24 à 21:44**, en arrière-plan avec `caffeinate`
  (`nohup caffeinate -i ollama pull qwen3-vl:8b-instruct > data/processed/ollama_pull.log 2>&1 &`) ;
  ≈ 336 Ko/s, ≈ 4 h estimées. Ollama **reprend** un téléchargement interrompu (fichiers `-partial`).
- **Dès qu'il est téléchargé** : le configurer (`CG_LLM_MODELE=qwen3-vl:8b-instruct` dans `.env`),
  vérifier que la réflexion est bien coupée (température 0 possible), puis **refaire l'évaluation
  complète sur les 200 questions** (`evaluation/evaluer_rag_llm_f5.py --seuil-extractif 0.71`,
  sans `--taille`), qui deviendra la mesure de référence de F5.

---

## D-017 — Réglages de F5 : critère d'abstention et graphe RAG

- **Date** : 2026-11-23
- **Statut** : **Acceptée (Sara, 2026-11-24)**, à présenter à l'encadrant

### Contexte
F5 doit répondre en citant exactement, ou s'abstenir. Mesures : `docs/analyses/qr_f5_val.md`
(validation ; réglage sur 60 contrats du train ; test fermé).

### Propositions retenues
1. **Critère de réglage du seuil d'abstention : l'exactitude équilibrée** (moyenne des bonnes
   réponses et des bonnes abstentions), et non l'exactitude simple, qui récompense l'abstention
   systématique quand 2/3 des questions n'ont pas de réponse. *Transparence : ce critère a été
   choisi après avoir vu l'échec du premier ; le défaut était néanmoins visible avant tout calcul.*
2. **Recherche** : hybride (RRF) ; extractif = premier résultat si similarité ≥ 0,71 (réglé sur le train).
3. **Graphe RAG** (LangGraph) : 5 passages de la recherche hybride ; LLM `CG_LLM_MODELE` (D-016),
   température 0, sans « réflexion », réponse JSON ; **toutes** les citations doivent exister mot
   pour mot (espaces normalisés seulement) dans le passage cité et faire au moins 15 caractères,
   sinon **abstention** ; chaque citation vérifiée reçoit ses positions dans le contrat.
4. **Comparaison extractif / LLM** sur les mêmes 200 questions de validation (graine 0), avec
   l'exactitude équilibrée comme mesure principale et le taux de réponses fausses en complément.

### Décision
**Acceptée** (Sara, 2026-11-24), avec deux précisions :
- **Le critère d'exactitude équilibrée a été choisi APRÈS l'échec du premier critère**
  (l'exactitude simple), en regardant **la validation uniquement** ; **le test n'a pas été touché**.
- **Réglages du graphe** : **5 passages** ; citations **vérifiées mot pour mot**, d'**au moins
  15 caractères** ; sinon **abstention**.

### Piste d'amélioration (séance 5/5)
Utiliser le **modèle NLI de F4** pour vérifier qu'un passage contient bien la réponse avant de
répondre (le passage « implique »-t-il la réponse du LLM ?), et **comparer** avec la vérification
actuelle (citation mot pour mot), sur les mêmes questions de validation.

---

## D-018 — Protocole de F3 (paires, annotation, kappa) et règle d'alerte v1

- **Date** : 2026-11-24
- **Statut** : **Acceptée (Sara, 2026-11-24)**, à présenter à l'encadrant

### Contexte
Le cahier des charges prévoit un mini-jeu de 30 à 50 paires de clauses annoté par Sara et Ilyas,
avec mesure du kappa de Cohen ; les alertes de F3 sont évaluées sur ces annotations. Les paires sont
préparées automatiquement, **jamais annotées automatiquement**.

### Proposition retenue
1. **Paires** : 47 paires de deux segments d'un même contrat de **validation** (test fermé), en
   4 types (fin du contrat ↔ renouvellement / préavis ; durée ↔ résiliation sans motif ; plafond ↔
   non plafonné ; résiliation sans motif ↔ obligations après la fin), choisies grâce aux annotations
   CUAD alignées (indépendant de tout modèle) ; 12 par type au plus, 2 par contrat et par type au
   plus, graine 0. Références dans `data/annotations/f3_paires/paires_v1.csv`.
2. **Grille** *(remplacée par D-020 : trois étiquettes du cahier des charges)* : `COMPATIBLES`, `A_VERIFIER`, `CONTRADICTION_APPARENTE`, `NON_COMPARABLE`
   (`docs/annotation/GUIDE_F3_PAIRES.md`) ; en cas de doute, `A_VERIFIER`. Annotation **indépendante**,
   puis kappa (4 étiquettes et « alerte oui/non »), discussion des désaccords, **étiquette de consensus**.
3. **Règle d'alerte v1, figée avant les annotations** (`docs/analyses/f3_alertes_v1_predictions.csv`,
   commité avant toute étiquette) : R1 NLI (≥ 0,5), R2 délais différents, R3 formule d'exception.
   Résultat brut : **41 alertes sur 47 paires** (R3 seule : 27 ; R1 : jamais) → règle **très peu
   sélective**, attendue avec une précision faible. Elle sert de **référence v1**, non modifiée.
4. **Évaluation** : précision, rappel et F1 de « alerte oui/non » contre le consensus ; et les mêmes
   mesures pour la référence triviale « toujours alerter ».
5. **Règle v2 éventuelle** : à concevoir après l'évaluation, mais **sans** la régler sur ces 47
   paires (elles serviraient alors deux fois) : il faudrait un nouveau lot de paires annotées.
6. **25 questions de F5** : rédigées par Sara et Ilyas (au moins 8 sans réponse), contrats de
   validation, références seulement (`docs/annotation/GUIDE_F5_QUESTIONS.md`).

### Décision
**Acceptée** (Sara, 2026-11-24), points 1 à 6 ci-dessus.

### Lien avec le cahier des charges (risque n°1)
La faiblesse de la règle v1 (41 alertes sur 47, R3 quasi partout) et le **non-transfert du NLI**
(R1 ne se déclenche jamais) correspondent au **risque n°1 prévu par le cahier des charges** : « le NLI
ne se transfère pas bien aux paires de clauses ». Son **plan de repli s'applique** : si les annotations
de Sara et d'Ilyas confirment cette faiblesse, la **détection inter-clauses sera présentée comme une
étude expérimentale**, **mesurée honnêtement** (précision, rappel, comparaison avec « toujours
alerter »), et non comme une fonctionnalité fiable.

---

## D-019 — Seuil de la confidentialité selon le critère de D-012, et architecture de F6

- **Date** : 2026-11-24
- **Statut** : **Acceptée (Sara, 2026-11-24)**, à présenter à l'encadrant

### Contexte
D-012 prévoyait de fixer le seuil de la confidentialité « sous le même critère, sur le dev, avant le
test ». Calcul (`evaluation/seuil_confidentialite.py`, dev ContractNLI, 2 872 segments, 1 198 phrases
d'évidence ; test fermé) :

| Seuil | Choisi par | Précision | Rappel (segments) | Rappel par évidence | F1 |
|---|---|---|---|---|---|
| **0,07** | critère D-012 (rappel par évidence max., précision ≥ 0,50) | 0,510 | 0,979 | **0,988** | 0,671 |
| 0,95 | F1 maximal (entraînement, D-012) | **0,852** | 0,873 | — | **0,862** |

### Options
1. **0,07 (critère à la lettre)** : ➕ cohérent avec les autres familles ; presque aucune clause
   manquée. ➖ une alerte sur deux fausse **dans des NDA** (18 % de segments positifs) ; dans un contrat
   commercial, où la confidentialité est bien plus rare, la précision serait **encore plus basse**.
2. **0,95 (F1 maximal)** : ➕ précision 0,85 pour un rappel de 0,87. ➖ s'écarte du critère commun.

### Architecture de F6 (implémentée)
API FastAPI (`src/cg/api/`) : importer un PDF, clauses (F2), questions (F5, RAG ou extractif),
alertes (F3, **expérimental**), hypothèse (F4) ; avertissement dans chaque réponse ; provenance de
chaque citation ; interface React (Vite) minimale (`frontend/`). Résultats de F2 enregistrés dans la
table `resultats` avec le nom du modèle (F7).

### Décision
**Acceptée** (Sara, 2026-11-24) :
- **Seuil de la confidentialité : 0,95.** C'est une **exception explicite au critère de D-012**,
  justifiée par la **différence de domaine** : le seuil est réglé sur des **NDA** (18 % de segments
  positifs), alors que l'application analyse des **contrats commerciaux**, où la confidentialité est
  bien plus rare ; la précision mesurée à 0,07 (0,51) y serait donc **surestimée**. **Décidé sur le
  dev, avant toute ouverture du test.**
- **Architecture de F6 : acceptée telle qu'implémentée.**

---

## D-020 — Grille d'annotation F3 alignée sur les trois étiquettes du cahier des charges

- **Date** : 2026-11-25
- **Statut** : **Acceptée (Sara, 2026-11-25)**

### Contexte
L'audit de conformité (`docs/AUDIT_CONFORMITE_2026-11-25.md`) a montré que la grille de D-018
(quatre étiquettes) ne suivait pas le cahier des charges, qui impose trois étiquettes pour F3 :
« potentiellement incompatible », « compatible », « information insuffisante ». **Aucune annotation
n'avait commencé.**

### Décision
Grille : `POTENTIELLEMENT_INCOMPATIBLE` (= alerte), `COMPATIBLE`, `INFORMATION_INSUFFISANTE`
(`docs/annotation/GUIDE_F3_PAIRES.md`, version 2) ; script du kappa et tests mis à jour. Le reste de
D-018 est inchangé (47 paires, annotation indépendante, kappa, consensus, règle v1 figée).

---

## D-021 — Cahier des charges de référence

- **Date** : 2026-11-25
- **Statut** : **En attente de l'encadrant** (question posée par Sara)

### Contexte
Deux documents existent : le **cahier des charges ContractGuardian** (11 pages, utilisé jusqu'ici) et
le **cahier des charges technique « ContractGuardian 360 »** de l'EMSI (version de travail du
03/11/2026). Ils diffèrent surtout sur la **comparaison de deux versions d'un contrat (V1/V2)** :
**extension** dans le premier, **obligatoire** (MVP, recette, scénario de soutenance) dans le second.

### Mesure conservatoire (Sara, 2026-11-25)
En attendant la réponse, la comparaison V1/V2 est **prévue en séance 4** (elle ne modifie aucun
modèle), pour être prête si elle est obligatoire.

### Décision
*En attente de l'encadrant.*

### Mise en œuvre par précaution (séance 4, 2026-11-30)
La comparaison V1/V2 est disponible (`src/cg/comparison/versions.py`, `GET /comparaisons`, onglet « Comparer
V1/V2 » ; D-032), sans aucun nouveau modèle. Le choix du cahier de référence reste **en attente de
l'encadrant** ; si la comparaison est obligatoire, il restera à l'évaluer sur des paires de versions réelles.

---

## D-022 — LLM de référence de F5 et vérification NLI dans le graphe RAG

- **Date** : 2026-11-26
- **Statut** : **Acceptée (Sara, 2026-11-26)**, telle que proposée

### Contexte
L'évaluation de référence (200 questions de validation, `docs/analyses/qr_f5_val.md`) a été faite avec
`qwen3-vl:8b-instruct`, comme prévu dans D-016. Résultats (exactitude équilibrée) : extractif 0,477 ;
RAG + LLM 0,529 ; **RAG + LLM + vérification NLI 0,561**. Le modèle répond en 8,1 s par question
(82 s pour `qwen3-vl:8b`), mais s'abstient trop peu (50 réponses sur 130 questions sans réponse).

### Options envisagées
1. **LLM de référence** : (a) `qwen3-vl:8b-instruct` ; (b) garder `qwen3-vl:8b` (« thinking »), 10 fois
   plus lent, non mesuré sur 200 questions.
2. **Vérification NLI dans le graphe** : (a) l'activer par défaut (étape « vérifier » : citation mot
   pour mot **et** passage qui implique la réponse) ; (b) la laisser comme piste d'évaluation seulement.
3. **Mode par défaut dans l'application** : (a) extractif (rapide) avec le LLM sur demande ; (b) LLM.

### Proposition retenue
- **1(a)** : `qwen3-vl:8b-instruct` devient le LLM de référence (défaut de `CG_LLM_MODELE`).
- **2(a)** : activer la vérification NLI dans le graphe, car c'est la meilleure variante mesurée sur la
  validation (+0,032 d'exactitude équilibrée ; 61 % de réponses fausses au lieu de 70 %).
- **3(a)** : rester en extractif par défaut, LLM sur demande, avec la mention « réponse à vérifier ».
- Régler ensuite, **en séance 2 et avant le gel**, un seuil d'abstention par courbe couverture / erreur
  (sur la validation), puis refaire la mesure sur les 200 questions.

### Décision (Sara, 2026-11-26 : acceptée telle que proposée)
- **`qwen3-vl:8b-instruct`** est le LLM de référence : défaut de `CG_LLM_MODELE` (`src/cg/config.py`,
  `.env.example`).
- **Vérification NLI dans le graphe** : `src/cg/recherche/verification_nli.py` (modèle de F4, seuil 0,5
  fixé d'avance) ; l'étape « vérifier » garde une réponse seulement si au moins un passage cité
  l'implique, sinon abstention (« réponse non impliquée par les passages cités (NLI) »).
- **Application** : mode **extractif par défaut** (API et interface) ; le mode LLM est proposé sur demande,
  avec la mention « réponse générée par un LLM local : à vérifier dans le texte cité » (`a_verifier`) et
  le type de vérification appliqué (`verification`).
- **Suite** : seuil d'abstention par courbe couverture / erreur (validation) en séance 2, avant le gel.

---

## D-023 — Corpus documentaire explicatif : sources (F5, cahier des charges section 5)

- **Date** : 2026-11-26
- **Statut** : **Acceptée (Sara, 2026-11-26)**, sans les sources 19 et 20, avec attribution affichée

### Contexte
Le cahier des charges prévoit un **petit corpus documentaire explicatif** (sources ouvertes, datées)
indexé **séparément** des contrats, pour expliquer les termes et les clauses (durée, résiliation,
responsabilité, confidentialité). Ce corpus **n'est pas** une donnée d'entraînement (règle 3) : il
sert seulement de base au RAG.

### Critères de sélection (fixés avant la recherche)
1. Licence **explicite et ouverte**, vérifiée sur la page de la source : CC BY 4.0, CC BY-SA 4.0,
   Open Government Licence v3.0 (OGL), ou œuvre du gouvernement fédéral américain (domaine public,
   17 U.S.C. § 105). 2. Gratuite, sans compte. 3. Datée (date de publication, de mise à jour ou de
   révision). 4. Explicative (glossaire, guide, notice), pas un avis sur un cas particulier.

### Sources proposées (20 ; licences vérifiées le 2026-11-26)

| # | Titre | URL | Éditeur | Date | Licence | Raison |
|---|---|---|---|---|---|---|
| 1 | Non-disclosure agreement | https://en.wikipedia.org/wiki/Non-disclosure_agreement | Wikipédia | révision du 2026-11-18 | CC BY-SA 4.0 | Définition de l'accord de confidentialité, types (unilatéral, mutuel) |
| 2 | Confidentiality | https://en.wikipedia.org/wiki/Confidentiality | Wikipédia | révision du 2026-11-11 | CC BY-SA 4.0 | Notion générale de confidentialité |
| 3 | Trade secret | https://en.wikipedia.org/wiki/Trade_secret | Wikipédia | révision du 2026-11-25 | CC BY-SA 4.0 | Ce que protège une clause de confidentialité, durée de protection |
| 4 | Breach of contract (dont *material breach*) | https://en.wikipedia.org/wiki/Breach_of_contract | Wikipédia | révision du 2026-10-04 | CC BY-SA 4.0 | Manquement, manquement grave : motifs de résiliation |
| 5 | Termination for convenience | https://en.wikipedia.org/wiki/Termination_for_convenience | Wikipédia | révision du 2025-07-13 | CC BY-SA 4.0 | Résiliation sans faute |
| 6 | Fundamental breach | https://en.wikipedia.org/wiki/Fundamental_breach | Wikipédia | révision du 2026-10-10 | CC BY-SA 4.0 | Manquement fondamental et clauses limitatives |
| 7 | Rescission (contract law) | https://en.wikipedia.org/wiki/Rescission_(contract_law) | Wikipédia | révision du 2026-08-28 | CC BY-SA 4.0 | Distinguer résolution et résiliation |
| 8 | Exclusion clause | https://en.wikipedia.org/wiki/Exclusion_clause | Wikipédia | révision du 2024-10-17 | CC BY-SA 4.0 | Clauses d'exclusion et de limitation de responsabilité |
| 9 | Indemnity | https://en.wikipedia.org/wiki/Indemnity | Wikipédia | révision du 2026-06-05 | CC BY-SA 4.0 | Indemnisation (souvent liée au plafond de responsabilité) |
| 10 | Liquidated damages | https://en.wikipedia.org/wiki/Liquidated_damages | Wikipédia | révision du 2026-06-24 | CC BY-SA 4.0 | Pénalités et dommages forfaitaires |
| 11 | Consequential damages | https://en.wikipedia.org/wiki/Consequential_damages | Wikipédia | révision du 2026-05-22 | CC BY-SA 4.0 | Dommages indirects, souvent exclus par les contrats |
| 12 | Force majeure | https://en.wikipedia.org/wiki/Force_majeure | Wikipédia | révision du 2026-09-29 | CC BY-SA 4.0 | Exonération de responsabilité, suspension, résiliation |
| 13 | Non-disclosure agreements (guidance) | https://www.gov.uk/government/publications/non-disclosure-agreements/non-disclosure-agreements | UK Intellectual Property Office (GOV.UK) | 2015-03-12 | OGL v3.0 | Guide public : objet d'un NDA, durée usuelle de confidentialité (3 à 5 ans) |
| 14 | Managing intellectual property and confidentiality | https://www.gov.uk/government/publications/managing-intellectual-property-and-confidentiality | UK government (GOV.UK) | 2023 | OGL v3.0 | Guide pratique de la confidentialité |
| 15 | Risk allocation and pricing approaches guidance note | https://www.gov.uk/government/publications/the-sourcing-and-consultancy-playbooks/risk-allocation-and-pricing-approaches-guidance-note-html | Cabinet Office / Government Commercial Function | mise à jour 2026-11-05 | OGL v3.0 | Plafonds de responsabilité (limites spécifiques et générale) |
| 16 | Model Services Contract — Guidance for buyers (v2.2A) | https://www.gov.uk/government/publications/guidance-on-the-model-services-contract | Cabinet Office, Government Legal Department | mise à jour 2025-09-01 | OGL v3.0 | Guide commenté d'un contrat type : durée, résiliation, responsabilité, confidentialité |
| 17 | FAR Part 49 — Termination of Contracts | https://www.acquisition.gov/far/part-49 | US General Services Administration | FAC 2026-01, en vigueur le 2026-03-13 | Domaine public (œuvre fédérale, 17 U.S.C. § 105) | Résiliation pour convenance et pour faute, préavis écrit |
| 18 | WIPO Guide to Trade Secrets and Innovation | https://www.wipo.int/publications/en/details.jsp?id=4748 | WIPO (OMPI) | 2024 | CC BY 4.0 | Secrets d'affaires et accords de confidentialité, vue internationale |
| 19 | Common Paper Mutual NDA — Standard Terms v1.0 | https://commonpaper.com/standards/mutual-nda/1.0/ | Common Paper | 2021-07-19 | CC BY 4.0 | Clauses types annotées (exceptions, durée, restitution) |
| 20 | Bonterms Cloud Terms v1.0 | https://bonterms.com/forms/bonterms-cloud-terms-v1/ | Bonterms | 2022 | CC BY 4.0 | Clauses types de durée, résiliation, plafond de responsabilité, confidentialité |

### Sources écartées
- **Wex (Cornell LII)** : licence CC BY-NC-SA dans une version ancienne (2.5) et conditions générales
  différentes selon les pages : **licence floue**.
- Blogs de cabinets d'avocats, Investopedia, Law Insider : contenus protégés (tous droits réservés).
- Textes de loi nationaux (par exemple l'Unfair Contract Terms Act) : ce sont des règles de droit d'un
  pays, pas des explications ; risque de laisser croire à un avis juridique.

### Limites à connaître
- Sources **anglo-saxonnes** (Royaume-Uni, États-Unis) et en partie **marchés publics** (15 à 17) :
  elles expliquent des notions, elles ne disent pas le droit applicable à un contrat donné.
- 19 et 20 sont des **clauses types**, pas des guides : utiles comme exemples de rédaction ; à retirer
  si Sara préfère un corpus purement explicatif.
- CC BY-SA et CC BY imposent de **citer l'auteur et la licence** : l'interface affichera la source,
  la date et la licence de chaque passage explicatif.

### Mise en œuvre proposée (après validation)
- Téléchargement dans `data/raw/explicatif/` (**jamais commité**), avec la date de consultation ;
  provenance et licences dans `docs/data_provenance.md`.
- Index **séparé** des contrats : tables `sources_explicatives` et `segments_explicatifs` (texte,
  section, embeddings, `tsv`), jamais mélangées avec `segments`.
- Dans le RAG : les passages explicatifs sont montrés au LLM dans un **bloc séparé** ; une réponse sur
  le contrat doit toujours citer le **contrat** ; un passage explicatif est cité comme « document
  explicatif » avec sa source.

### Décision
**Acceptée** (Sara, 2026-11-26) :
- **18 sources** : les sources **19 (Common Paper) et 20 (Bonterms) sont retirées** (clauses types, pas
  des guides explicatifs).
- **Attribution obligatoire affichée dans les réponses** pour les sources CC BY-SA (Wikipédia) — et,
  par cohérence, pour toutes : titre, éditeur ou auteurs (« Wikipedia contributors »), date de la
  version, licence et URL, à côté de chaque passage explicatif cité.

---

## D-024 — Vrai BM25 pour la recherche par les mots (F5)

- **Date** : 2026-11-26
- **Statut** : **Acceptée (Sara, 2026-11-26)** : option (a)

### Contexte
L'audit a montré que la recherche « par les mots » utilisait `ts_rank_cd` de PostgreSQL, qui **n'est pas
BM25**, alors que le cahier des charges demande BM25 + embeddings (F5, ablations section 9).

### Méthode (fixée avant la mesure)
- **Mots** : ceux de PostgreSQL (lexèmes de `to_tsvector('english', …)`, colonne `tsv`), pour que la
  comparaison ne mesure que la **formule de classement**.
- **BM25 Okapi**, idf = ln(1 + (N − n + 0,5) / (n + 0,5)), calculé sur les segments **du contrat
  interrogé** (la recherche se fait dans un seul contrat) ; **k1 = 1,2 et b = 0,75**, valeurs usuelles,
  **non réglées**.
- Code : `src/cg/recherche/bm25.py` ; modes `bm25` et `hybride_bm25` de `rechercher` (le mode par défaut
  ne change pas tant que la décision n'est pas prise).
- **Comparaison** sur les mêmes questions de validation avec réponse (809), 10 premiers résultats :
  rappel@1, @3, @5, @10 et MRR, pour : texte intégral PostgreSQL, BM25, embeddings, hybride actuel,
  hybride BM25 (`evaluation/evaluer_recherche_bm25.py`).

### Options après la mesure (à décider par Sara)
(a) remplacer le texte intégral par BM25 dans l'hybride ; (b) garder l'hybride actuel et présenter BM25
comme ablation.

### Résultats (validation, 809 questions avec réponse ; `docs/analyses/recherche_bm25_val.md`)
| Recherche | rappel@1 | rappel@3 | rappel@5 | rappel@10 | MRR |
|---|---|---|---|---|---|
| Texte intégral PostgreSQL | 0,208 | 0,417 | 0,518 | 0,638 | 0,334 |
| BM25 | 0,347 | 0,519 | 0,585 | 0,672 | 0,447 |
| Embeddings | 0,313 | 0,468 | 0,543 | 0,642 | 0,411 |
| Hybride actuel (PostgreSQL + embeddings) | 0,323 | 0,503 | 0,586 | 0,682 | 0,433 |
| **Hybride BM25 + embeddings** | **0,368** | **0,532** | **0,602** | **0,696** | **0,469** |

### Proposition retenue
**Option (a)** : l'hybride BM25 + embeddings devient la recherche par défaut. Conséquence : le seuil
extractif (0,71) et la collecte de D-025 ont été faits avec l'hybride actuel ; il faudra les **refaire
sur le train** avec la nouvelle recherche avant la mesure sur la validation (environ 30 min de LLM).

### Décision
**Acceptée** (Sara, 2026-11-26) : **option (a)**, l'hybride **BM25 + embeddings** devient la recherche
par défaut ; le **seuil extractif est re-réglé sur le train** (60 contrats, graine 0, critère
d'exactitude équilibrée de D-017) avec la nouvelle recherche.

### Mise en œuvre (2026-11-26)
- `RECHERCHE_PAR_DEFAUT = "hybride_bm25"` (`src/cg/recherche/hybride.py`) : API et graphe RAG l'utilisent.
- **Seuil extractif re-réglé sur le train** (`evaluation/evaluer_qr_f5.py --recherche hybride_bm25`) :
  **0,71, inchangé**. Validation (2 492 questions) : exactitude équilibrée **0,524** (0,521 avec
  l'ancienne recherche) ; bonnes réponses 14,8 % (12,0 %) ; bonnes abstentions 90,0 % (92,2 %).

---

## D-025 — Seuil d'abstention du RAG par courbe couverture / erreur (F5, amélioration 2)

- **Date** : 2026-11-26
- **Statut** : **Acceptée (Sara, 2026-11-26)** : critère A (critère écrit avant le calcul, commit `03e88b0`)

### Contexte
Sur la validation, le RAG s'abstient trop peu (D-022). L'audit prévoit de régler le seuil d'abstention
avec une **courbe couverture / erreur**, sur des questions de **réglage du train** (jamais la validation
pour régler, jamais le test).

### Ce qui est seuillé
La **probabilité « implique »** du modèle NLI de F4 : p = max, sur les passages cités, de
P(Entailment | passage, réponse). Une réponse vérifiée mot pour mot est gardée si p ≥ s, sinon
abstention. Seuils essayés : s = 0,05 ; 0,10 ; … ; 0,95, plus « sans NLI ». Aujourd'hui s = 0,5 (fixé
d'avance, D-017).

### Questions de réglage
Les questions des **60 contrats du train** déjà utilisés pour régler l'extractif (`evaluer_qr_f5.py`,
graine 0) ; **200 questions tirées avec la graine 0**, comme pour la validation. Mêmes réglages du LLM
(`qwen3-vl:8b-instruct`, 5 passages, recherche hybride actuelle).

### Définitions
- **Couverture** = réponses données / questions.
- **Erreur** = réponses fausses / réponses données (fausse = aucun segment annoté cité, y compris une
  réponse à une question sans réponse).
- **Exactitude équilibrée** = (bonnes réponses / questions avec réponse + bonnes abstentions /
  questions sans réponse) / 2.

### Critère proposé (à accepter AVANT le choix du seuil)
- **Option A (recommandée)** : le seuil qui **maximise l'exactitude équilibrée** sur les 200 questions
  de réglage ; en cas d'égalité, le **plus élevé** (le plus prudent). Cohérent avec D-017.
- **Option B** : le seuil le plus bas dont l'**erreur ≤ 30 %** (couverture maximale sous contrainte
  d'erreur) ; si aucun seuil n'y arrive, repli sur l'option A.
- Dans les deux cas : la courbe couverture / erreur est tracée et publiée ; le seuil choisi est
  ensuite **appliqué tel quel** aux 200 questions de validation (mêmes questions, même graine).

### Déroulement prévu
1. Collecter les réponses du LLM sur les 200 questions de réglage et leur probabilité NLI (ne dépend
   pas du critère). 2. **Attendre l'accord de Sara sur le critère.** 3. Choisir le seuil, tracer la
   courbe. 4. Mesurer sur la validation (étape 3 de la séance, avec le corpus explicatif).

### Décision
**Acceptée** (Sara, 2026-11-26) : **critère A** (maximiser l'exactitude équilibrée sur les 200 questions
de réglage du train ; égalité → seuil le plus élevé), appliqué aux réponses collectées avec la
recherche retenue par D-024 (hybride BM25).

### Résultat (2026-11-26, train uniquement)
- Collecte : 200 questions de réglage (60 contrats du train, graine 0 ; 65 avec réponse), recherche
  hybride BM25, `qwen3-vl:8b-instruct`. *Incident* : deux collectes identiques ont tourné en même
  temps et écrit dans le même fichier (198 paires identiques, 2 différentes) ; règle fixée **avant**
  le calcul du seuil : garder la **première** réponse de chaque question (fichier brut conservé).
- **Seuil choisi : 0,85** (exactitude équilibrée 0,571 ; couverture 19,5 % ; erreur 59 % ; contre 0,491,
  44 % et 75 % sans NLI, et 0,546 au seuil 0,5). Courbe : `docs/analyses/courbe_abstention_rag_train_hybride_bm25.png`.
- **Prudence** : entre 0,35 et 0,95, l'exactitude équilibrée varie peu (0,546 à 0,571) ; sur 200 questions,
  une partie de ces écarts est due au hasard. Le seuil est appliqué tel quel à la validation.
- Appliqué dans `src/cg/recherche/verification_nli.py` (`SEUIL_NLI_RAG = 0.85`).

---

## D-026 — Mesure de la fidélité des réponses du RAG (F5, section 9)

- **Date** : 2026-11-26
- **Statut** : **Acceptée (Sara, 2026-11-26)**

### Ce qu'on mesure
Une réponse est **fidèle** si **tout** ce qu'elle affirme est contenu dans les passages qu'elle cite.
Ce n'est **pas** l'exactitude : une réponse peut être fidèle à un passage qui ne répond pas à la question
(c'est déjà mesuré par l'exactitude), ou juste mais ajouter des éléments absents du passage (infidèle).

### Méthode proposée (trois niveaux)
1. **Référence humaine (mesure principale)** : Sara et Ilyas annotent **indépendamment** un échantillon
   de **50 réponses données** par le RAG sur la validation (tirées avec la graine 0), avec trois
   étiquettes : `FIDELE` (tout est dans le passage cité), `PARTIELLEMENT_FIDELE` (un élément n'y est
   pas, ou est généralisé), `NON_FIDELE` (contredit ou invente). Kappa de Cohen, puis référence par
   consensus. Fichiers d'annotation **sans texte** (identifiants seulement, règle 5), comme pour F3.
2. **Contrôle automatique des éléments critiques** (indépendant des modèles) : on extrait de la réponse
   les **nombres, durées, montants, pourcentages et dates** (« 30 days », « two years », « $1,000,000 »)
   et on vérifie que chacun figure dans les passages cités (en reconnaissant « thirty (30) » = « 30 »).
   Mesure : part des réponses dont tous les éléments critiques sont retrouvés.
3. **Score NLI** (modèle de F4) : probabilité que les passages cités impliquent la réponse. Rapporté
   **à titre indicatif seulement**.

Écarté : **un LLM juge** (le même LLM local jugerait ses propres réponses : biais d'auto-évaluation ;
un autre LLM demanderait un nouveau téléchargement et ne serait pas validé).

### Limites
- **50 réponses** : intervalle de confiance large (environ ± 14 points à 95 %) ; c'est une estimation,
  pas une preuve. Coût : environ 1 heure d'annotation chacun.
- Le contrôle des éléments critiques **ignore les paraphrases et les négations** (« may » contre
  « may not ») : il ne détecte que les chiffres et dates inventés.
- Le score NLI **n'est pas indépendant** : le même modèle filtre déjà les réponses (D-022), donc il
  surestime la fidélité ; et il a été entraîné sur des NDA (ContractNLI), pas sur des réponses de RAG.
- Les annotateurs connaissent le système : risque de complaisance ; le guide fixera des règles écrites
  (comme pour F3).

### Décision
**Acceptée** (Sara, 2026-11-26) : les trois niveaux (référence humaine sur 50 réponses, contrôle des
éléments critiques, score NLI indicatif), avec leurs limites.

### Mise en œuvre et premiers résultats (2026-11-27)
- Code : `src/cg/recherche/fidelite.py` (niveau 2), `evaluation/mesurer_fidelite_f5.py` (niveaux 2 et 3,
  tirage du niveau 1), `cg.annotation.accord --grille f5`, guide `docs/annotation/GUIDE_F5_FIDELITE.md`.
- **Précision de méthode** (choisie avant le tirage) : les 50 réponses sont tirées parmi **toutes les
  réponses vérifiées mot pour mot** (98), qu'elles soient gardées ou rejetées par le NLI, pour pouvoir
  aussi juger le filtre NLI ; l'information « gardée / rejetée » n'est pas montrée aux annotateurs.
- Niveau 2 : 78,6 % des réponses avec un élément critique le retrouvent dans le passage cité ; **100 %
  (7 sur 7) parmi les réponses gardées** par le NLI ; les 6 réponses fautives ont toutes été rejetées.
  Détail : `docs/analyses/qr_f5_val.md`.
- Niveau 1 : **en attente de l'annotation** par Sara et Ilyas.

---

## D-027 — Place du corpus explicatif dans l'application (F5)

- **Date** : 2026-11-27
- **Statut** : **Acceptée (Sara, 2026-11-30)** : option (a)

### Contexte
D-023 a ajouté le corpus explicatif au RAG (bloc séparé). Mesure sur les 200 questions de validation
(`docs/analyses/qr_f5_val.md`) : **2 réponses sur 105** citent un document explicatif ; exactitude
équilibrée 0,548 contre 0,560 sans corpus (écart de quelques questions) ; temps de réponse **doublé**
(9,8 s contre 4,2 s). Les questions CUAD portent sur le contenu du contrat ; le corpus sert à
**expliquer des termes**, ce que ces questions ne mesurent pas. Le cahier des charges demande pourtant
des questions-réponses « sur le contrat **et** sur un petit corpus documentaire explicatif ».

### Options
1. **(a) Deux modes séparés** : « Question sur le contrat » (RAG contrat seul, la meilleure
   configuration mesurée) et « Expliquer un terme » (recherche et réponse dans le corpus explicatif
   seul, avec attribution, présentée comme information générale, **pas** comme lecture du contrat).
2. **(b) Garder le bloc explicatif** dans chaque réponse sur le contrat (état actuel de l'API).
3. **(c) Retirer** le corpus de l'application (le garder seulement pour une évaluation).

### Proposition retenue
**(a)** : le contrat reste la seule preuve des réponses sur le contrat, la réponse est deux fois plus
rapide, et le corpus garde une place claire. Le mode « Expliquer un terme » sera évalué sur des
**questions de définition** ajoutées aux 25 questions annotées par Sara et Ilyas (par exemple 5 sur 25).
En attendant la décision, l'API garde l'état actuel (option b).

### Décision (Sara, 2026-11-30)
**Option (a) acceptée** : deux modes séparés.
- **« Question sur le contrat »** : RAG sur le contrat seul (hybride BM25, NLI 0,85).
- **« Expliquer un terme »** : corpus explicatif seul, avec l'attribution de chaque source et la mention
  « **Information générale, pas une lecture du contrat.** ».
- **Évaluation** : **5 questions de définition** parmi les 25 questions F5 (au moins 4 avec réponse dans
  le corpus, 1 sans) ; guide des questions mis à jour (version 2).

### Mise en œuvre (2026-11-30)
- `construire_graphe_explication` (`src/cg/recherche/graphe.py`) : chercher (corpus explicatif seul, 3
  passages) → générer → vérifier chaque extrait mot pour mot (sinon abstention) ; route `POST /explications` ;
  la question sur le contrat n'utilise plus le bloc explicatif. Interface : choix « Expliquer un terme ».
- Ce mode n'applique **pas** la vérification NLI (le modèle de F4 est entraîné sur des contrats, pas sur
  des définitions) : seulement la vérification mot pour mot. À revoir après l'évaluation sur les 5 questions.
- Essai réel : « What is a liability cap? » → guide MSC p. 117 (OGL) ; « force majeure » → Wikipédia
  (CC BY-SA) ; « poison pill » (absent du corpus) → abstention.
- Guide `docs/annotation/GUIDE_F5_QUESTIONS.md` v2 ; colonne `mode` ; `cg.annotation.positions --source`.


---

## D-028 — Section, statut d'extraction et rectangles des segments (F1, F6)

- **Date** : 2026-11-30
- **Statut** : **Acceptée (Sara, 2026-11-30)**

### Contexte
Le cahier des charges demande pour chaque segment la **section** et le **statut d'extraction** (F1), et
des clauses **surlignées** dans le PDF (F6). L'audit les classait « manquant ». Contrainte : **ne pas
changer le texte ni le découpage**, sinon les modèles (F2, F4, F5) ne seraient plus valables.

### Méthode
- Le PDF est relu en mode « blocs » (D-008) ; chaque bloc PyMuPDF est replacé dans le texte complet ;
  **garde-fou** : le texte reconstruit doit être identique au texte enregistré, sinon arrêt.
- **Statut d'une page** : `texte` ; `peu_de_texte` (< 200 caractères) ; `sans_texte` (OCR nécessaire).
  Le segment reprend le statut de sa page.
- **Rectangles** : ceux des blocs recouverts par le segment, `[page, x0, y0, x1, y1]` (points PDF).
- **Section** : dernier titre repéré avant le segment. **Heuristique** : bloc court (≤ 120 caractères,
  ≤ 2 lignes) commençant par « ARTICLE », « SECTION » ou une numérotation suivie d'un intitulé, ou
  entièrement en majuscules. **Limites** : un titre collé au début d'un paragraphe n'est pas repéré ;
  un en-tête en majuscules (« CONFIDENTIAL TREATMENT REQUESTED ») peut être pris pour un titre.
- Code : `src/cg/ingestion/metadonnees.py`, `completer_metadonnees.py` ; `db/init/004_metadonnees.sql` ;
  calcul à l'import dans l'API ; champs `section`, `statut_extraction`, `rectangles` dans `/clauses`.

### Résultats (408 contrats CUAD)
Texte reconstruit identique pour **les 408** ; 96 244 segments complétés, **tous** avec rectangle(s)
(un en moyenne) ; 94 % avec une section ; pages : 7 263 `texte`, 324 `peu_de_texte`, **48 `sans_texte`**
(23 contrats). Les 2 contrats importés avant D-028 n'ont pas gardé leur PDF : statut seulement.

### Décision
**Acceptée** (Sara, 2026-11-30).

---

## D-029 — Baseline BM25 pour F2 (extraction de clauses)

- **Date** : 2026-11-30
- **Statut** : **Acceptée (Sara, 2026-11-30)**

### Contexte
Le cahier des charges (F2) demande de comparer une baseline **mots-clés et BM25** au Transformer, sur
le même jeu de test. La baseline mots-clés existe ; BM25 manquait (audit).

### Méthode (fixée avant le calcul)
- **Requêtes sans étiquette** : pour chaque catégorie CUAD d'une famille, la requête « catégorie.
  description » de CUAD (la même que pour F5) ; score d'un segment pour une famille = **maximum** des
  scores BM25 de ses catégories.
- **BM25** : le même que F5 (D-024) : lexèmes PostgreSQL, idf calculé sur les segments **du contrat**,
  k1 = 1,2, b = 0,75 (non réglés).
- **Seuil** : choisi **sur la validation** avec le critère de D-012, comme pour TF-IDF et le Transformer :
  rappel par annotation maximal sous précision par segment ≥ 0,50, famille par famille ; seuils essayés =
  quantiles des scores (pas de 0,5 %).
- Comparaison sur les **3 familles CUAD** (la confidentialité vient de ContractNLI, D-009, autre jeu) ;
  la baseline mots-clés (sans seuil) est recalculée dans le même script ; TF-IDF et Transformer sont
  repris de D-012 (même critère, même validation).

### Résultats (validation ; `docs/analyses/f2_bm25_calibration_val.md`)
- **durée** : seuil 10,9 → rappel par annotation **0,197** (précision 0,667) ; TF-IDF 0,870, Transformer 0,909.
- **résiliation** et **responsabilité** : **aucun seuil n'atteint la précision 0,50** (max 0,333 et 0,455).
- Mots-clés : rappel par annotation 0,750 / 0,562 / 0,784, mais précision 0,09 à 0,21 (non admissible).
- **Lecture** : BM25 est le meilleur classement par mots pour **retrouver un passage** (F5), mais sans
  apprentissage il ne sait pas **décider qu'un segment est une clause** (F2). Le choix des modèles de F2
  (D-012) ne change pas.
- **Seuils figés pour la comparaison finale sur le test** (proposés, voir D-031) : durée 10,903 (critère
  de D-012) ; résiliation 9,130 et responsabilité 10,134 (meilleur F1 par segment sur la validation,
  puisque le critère n'est pas atteignable).

### Décision
**Acceptée** (Sara, 2026-11-30).

---

## D-030 — Calibration des scores de F2 et du NLI (amélioration 1 du cahier des charges)

- **Date** : 2026-11-30
- **Statut** : **Acceptée (Sara, 2026-11-30)**

### Contexte
Un score de 0,9 ne veut pas forcément dire « juste 9 fois sur 10 ». Le cahier des charges propose de
**calibrer** les scores pour afficher une **certitude** honnête. Contrainte : ne changer **aucune
décision** (les seuils de D-012, D-014, D-019, D-025 restent appliqués aux scores bruts).

### Scores calibrés
- **F2**, par famille, probabilité qu'un segment relève de la famille, avec le modèle retenu : durée et
  responsabilité (Transformer atténué), résiliation (TF-IDF), sur les segments PDF de **validation**
  CUAD ; confidentialité (Transformer), sur les segments du **dev** de ContractNLI.
- **F4 (NLI au niveau du document)** : pour chaque couple (document, hypothèse) du **dev** où le système
  affirme « implique » ou « contredit » (seuil 0,85), probabilité que l'étiquette affirmée soit juste,
  à partir du score max(s_E, s_C).
- Les **alertes F3** ne sont pas calibrées : il faut d'abord les annotations humaines.

### Méthode (fixée avant le calcul)
- **Platt** (régression logistique sur le logit du score brut ; deux paramètres, peu sensible au
  sur-apprentissage avec peu d'exemples positifs) — l'isotonique est écarté pour cette raison.
- **Validation croisée à 2 plis par contrat** (contrats répartis avec la graine 0) : on ajuste sur un
  pli, on mesure sur l'autre, puis l'inverse ; les mesures portent sur des données **non vues** par le
  calibreur.
- **Mesures** : ECE (erreur de calibration attendue, 10 intervalles égaux) et score de Brier, avant et
  après ; diagramme de fiabilité.
- **Règle d'adoption (fixée d'avance)** : un calibreur est adopté pour un score si l'ECE diminue sur
  données non vues ; il est alors réajusté sur toute la validation (ou tout le dev) et sert **seulement
  à l'affichage** de la certitude. Le test reste fermé.

### Résultats (`docs/analyses/f2_bm25_calibration_val.md`, figure `calibration_validation.png`)
| Score | ECE brut → calibré (non vu) | Paramètres adoptés (a, b) |
|---|---|---|
| F2 durée | 0,0074 → 0,0024 | 0,776 ; −1,607 |
| F2 résiliation | 0,0083 → 0,0012 | 0,832 ; −1,593 |
| F2 responsabilité | 0,0057 → 0,0017 | 0,626 ; −2,243 |
| F2 confidentialité | 0,078 → 0,013 | 0,755 ; −2,020 |
| F4 NLI (document) | **0,213 → 0,049** | 1,355 ; −3,879 |

Certitude = 1 / (1 + exp(−(a · logit(score) + b))). Tous les scores bruts sont **trop optimistes** ;
les 5 calibreurs sont adoptés **pour l'affichage** (`src/cg/calibration.py` ; champ `certitude` des
routes `/clauses` et `/nli`). Aucune décision ne change.

### Décision
**Acceptée** (Sara, 2026-11-30).

---

## D-031 — Gel des modèles et des seuils avant l'ouverture du test

- **Date** : 2026-11-30
- **Statut** : **Acceptée et déclarée (Sara, 2026-11-30)** — gel en vigueur

### Contexte
Les séances 2 et 3 ont terminé tout ce qui modifie un modèle, un seuil ou le RAG. Le gel fixe la liste
**définitive** des modèles et des seuils ; après lui, plus aucun réglage, puis (séance 5) l'ouverture
**unique** du test sur décision écrite de Sara. Les séances 4 (application) et 6 (annotations) ne
modifient aucun modèle.

### Ce qui serait figé

| Fonction | Modèle (fichier, empreinte SHA-256 tronquée) | Réglages et seuils | Décisions |
|---|---|---|---|
| F1 | PyMuPDF 1.28.2, mode « blocs » ; découpage v1 | statut de page : < 200 caractères = `peu_de_texte` ; titres : heuristique | D-008, D-028 |
| F2 durée | Legal-BERT small, poids atténué (`f2-cuad-legal-bert-small-poids-racine`, `73343da024345072`) | seuil **0,27** | D-012 |
| F2 résiliation | TF-IDF bigrammes + régression logistique, C = 10 (`f2-resiliation-tfidf.joblib`, `a5d709420946dc19`) | seuil **0,54** | D-011, D-012 |
| F2 responsabilité | même Transformer que la durée | seuil **0,34** | D-012 |
| F2 confidentialité | Legal-BERT small (`f2-confidentialite-legal-bert-small`, `a756618c664935a0`) | seuil **0,95** | D-013, D-019 |
| F2 baselines (comparaison finale) | mots-clés (`cg.extraction.mots_cles`) ; BM25 (k1 1,2 ; b 0,75) | BM25 : durée 10,903 ; résiliation 9,130 ; responsabilité 10,134 | D-006, D-029 |
| F3 | règle d'alerte v1 (paires du même thème) ; NLI de F4 non utilisé pour décider | inchangée (figée avant les annotations) | D-018, D-020 |
| F4 | Legal-BERT small, paires (`f4-nli-legal-bert-small`, `dc9ae866d5793e52`) | seuil document **0,85** ; évidence **0,95** | D-014 |
| F5 recherche | bge-small-en-v1.5 (384 dimensions) + **BM25** (k1 1,2 ; b 0,75), fusion RRF (k = 60), recherche dans le contrat | 5 passages pour le LLM ; 10 pour l'extractif | D-015, D-024 |
| F5 extractif | premier passage si similarité ≥ **0,71** | seuil réglé sur le train | D-017, D-024 |
| F5 RAG | `qwen3-vl:8b-instruct` (Ollama `70e58e37beb1`), température 0,6, top_p 0,95, top_k 20, graine 0, contexte 8 192 | citation mot pour mot ≥ 15 caractères ; vérification NLI **0,85** ; contrat seul | D-016, D-017, D-022, D-025, D-027 |
| F5 « Expliquer un terme » | même LLM ; corpus explicatif (18 sources, 6 349 segments) | 3 documents ; extraits vérifiés mot pour mot | D-023, D-027 |
| Certitude affichée | Platt (`models/calibration.json`, `04b1b305aef1c14d`) | paramètres de D-030 (affichage seulement) | D-030 |

### Conditions avant de déclarer le gel
1. **Relecture par Ilyas** des PR #18 et suivantes (demandée par Sara).
2. Décisions **D-028, D-029, D-030** acceptées (ou corrigées) par Sara.
3. Versions exactes des dépendances figées (`requirements.lock`, séance 4) : un changement de version
   de PyMuPDF, de transformers ou d'Ollama pourrait changer les résultats.

### Après le gel (rappel)
- Interdit : réentraîner, changer un seuil, changer la recherche ou le prompt du RAG.
- Permis : l'interface, l'export, la traçabilité, la documentation (séance 4) ; les annotations F3 et
  F5 et leurs mesures (séance 6) ; le corpus personnel (séance 5), **jamais** utilisé pour régler.
- Le test (CUAD : 102 contrats ; ContractNLI : partition officielle) s'ouvre **une seule fois**, sur
  **décision écrite de Sara** dans ce fichier.

### Décision
**Contenu accepté** (Sara, 2026-11-30) ; statut « **Acceptée, à déclarer en séance 4** ». Le gel sera
déclaré officiellement en séance 4, quand :
1. les dépendances seront figées (versions exactes dans `requirements.txt` et `package-lock.json`) ;
2. la relecture d'Ilyas sera obtenue **ou**, à défaut, après une **date limite proposée**
   et acceptée par Sara (ses remarques éventuelles seront traitées avant la déclaration).
Après la déclaration : **plus aucune modification de modèle ou de seuil**.

### Préparation de la déclaration (séance 4, 2026-11-30)
- **Dépendances figées** (condition 1, remplie) : `requirements.txt` en versions exactes (`==`, dépendances
  directes) ; `requirements-lock.txt` (environnement complet, `pip freeze`, 210 paquets ; `pip check` :
  aucune incohérence) ; `frontend/package.json` en versions exactes, `package-lock.json` synchronisé.
  Environnement : Python 3.11.18 ; Node 24.19.0, npm 11.17.0 ; Ollama 0.40.16 (`qwen3-vl:8b-instruct`,
  `70e58e37beb1`) ; PostgreSQL 17.12 + pgvector 0.8.7 (image `pgvector/pgvector:0.8.7-pg17`).
- **Date limite proposée pour la relecture d'Ilyas** (condition 2) : **jeudi 2026-12-03, 23:59**. Sans
  relecture à cette date, le gel est déclaré ; ses remarques ultérieures ne pourront plus modifier un
  modèle ou un seuil (seulement la documentation ou l'application). *À accepter par Sara.* — **sans objet** :
  Sara a indiqué que la relecture avait eu lieu en présentiel (voir la déclaration ci-dessous).

### Déclaration du gel (Sara, 2026-11-30)
- **Relecture** (condition 2) : **relecture faite par ILyas394 en présentiel, sur le poste de Sara, le
  2026-11-26** ; avis GitHub éventuel en complément. *(Date communiquée par Sara le 2026-11-30.)*
- **Dépendances** (condition 1) : figées (voir ci-dessus).
- **Modèles au moment de la déclaration** : les 5 fichiers sont **conformes** aux empreintes du tableau
  (`cg.gel.verifier_modeles()`). Le registre `src/cg/gel.py` reprend le tableau ; il contient en plus le
  paramètre de la comparaison V1/V2 (0,6, D-032), figé lui aussi (**ajout accepté par Sara, 2026-11-30**).
- **À partir de cette déclaration : aucun modèle ni aucun seuil ne peut plus changer.** Les remarques de
  relecture ultérieures ne peuvent modifier que la documentation ou l'application (sans effet sur les
  sorties des modèles). Prochaine étape : décision écrite d'ouverture du test, signée par Sara (D-033).

---

## D-032 — Choix techniques de l'application (séance 4, sans modification de modèle)

- **Date** : 2026-11-30
- **Statut** : **Acceptée (Sara, 2026-11-30)**, avec une limite ajoutée (seuil de la comparaison V1/V2)

### Contexte
La séance 4 complète l'application (F6, F7) et la documentation, **sans changer aucun modèle ni seuil**
(D-031 ; vérifié par `tests/test_gel.py`, qui compare les seuils du code à ceux du gel).

### Choix faits
1. **PDF surligné** : rendu **côté serveur** de chaque page en image (PyMuPDF), avec les rectangles des
   segments (D-028) colorés par famille et le passage cité encadré en rouge ; pas de lecteur PDF dans le
   navigateur (aucune nouvelle dépendance). Les PDF importés sont **conservés** dans `data/imports/`
   (jamais commités) ; les contrats importés avant la séance 4 doivent être réimportés pour être affichés.
2. **Revue humaine** : table `revues` ; trois statuts (`a_verifier`, `verifie`, `rejete`) pour une clause,
   une alerte ou une réponse ; statut conservé et repris dans les rapports.
3. **Traçabilité (F7)** : table `executions` ; chaque question (extractive ou LLM), explication, hypothèse
   NLI, calcul d'alertes et comparaison enregistre l'entrée, les **versions figées** (`cg.gel`), les
   **passages récupérés** (segment, page, positions, rangs, scores), le résultat et la durée ; consultable
   par `GET /executions/{id}` et dans l'interface.
4. **Rapports** : JSON et PDF (PyMuPDF), avec avertissement, limites, versions, clauses (score,
   certitude, provenance, revue), alertes, questions posées.
5. **Limites affichées** : 6 limites (langue et droit, pas d'avis juridique, données d'apprentissage
   américaines, pas d'OCR, alertes expérimentales, certitude indicative), dans l'interface et les rapports.
6. **Comparaison V1/V2** (préparée par précaution, D-021) : alignement des segments par `difflib`,
   « modifié » si similarité ≥ 0,6 ; familles touchées reprises de F2 ; aucun nouveau modèle ; aucune
   appréciation de la portée juridique.
7. **MLflow complet** : ajout du critère de choix de F2, du seuil de la confidentialité, des prédictions
   de la règle F3 v1 et d'une exécution « gel-D031 » (seuils, empreintes, fichiers de dépendances).
   Les seuils de F2 recalculés sont **identiques** à D-012 (0,27 ; 0,54 ; 0,34).

### Décision
**Acceptée** (Sara, 2026-11-30), avec cette précision :
- **Limite** : le seuil de la comparaison V1/V2 (**similarité ≥ 0,6** pour parler de « modifié » plutôt que
  de « supprimé + ajouté ») est un **paramètre fixé à la main, non évalué quantitativement**. Il est
  mentionné dans les **limites affichées** (interface et rapports), dans la **fiche encadrant**, et figé
  dans le registre du gel (`cg.gel.SEUILS`, vérifié par `tests/test_gel.py`).

---

## D-033 — Décision écrite d'ouverture des jeux de test (évaluation finale unique)

- **Date de rédaction** : 2026-11-30
- **Statut** : **Texte validé (Sara, 2026-11-30) — en attente de signature.** Tant qu'elle n'est pas signée ci-dessous,
  **aucun jeu de test n'est ouvert** (garde-fous `ouvrir_test=True` dans `charger_segments` et
  `charger_contractnli`).

### Préalable
Le gel des modèles et des seuils est **déclaré** (D-031, 2026-11-30). Rien de ce qui est figé ne change
avant, pendant ou après l'ouverture.

### Jeux ouverts (une seule fois)
| Jeu | Contenu | Sert à évaluer |
|---|---|---|
| **CUAD, partition de test** | 102 contrats (`test.json` officiel de CUAD, commit `7aad649` ; `data/splits/cuad_v1_splits.json`, D-004) | F2 (durée, résiliation, responsabilité), baselines, F5 |
| **ContractNLI, partition de test officielle** | 123 documents (chiffre publié par les auteurs ; non recompté, pour ne pas ouvrir le test) | F2 confidentialité, F4 |
Hors de cette décision : le corpus personnel (D-034 : démonstration et recette, jamais pour régler) et les
annotations humaines F3 et F5 (séance 6).

### Modèles et seuils évalués (figés, D-031 ; empreintes SHA-256 tronquées vérifiées avant le calcul)
| Fonction | Modèle (empreinte) | Seuils |
|---|---|---|
| F2 durée, responsabilité | `f2-cuad-legal-bert-small-poids-racine` (`73343da024345072`) | 0,27 ; 0,34 |
| F2 résiliation | `f2-resiliation-tfidf.joblib` (`a5d709420946dc19`) | 0,54 |
| F2 confidentialité | `f2-confidentialite-legal-bert-small` (`a756618c664935a0`) | 0,95 |
| F2 baselines | mots-clés ; BM25 (k1 1,2 ; b 0,75) | BM25 : 10,903 ; 9,130 ; 10,134 |
| F2 TF-IDF pour les 3 familles CUAD (comparaison) | TF-IDF bigrammes, C = 10, réentraîné sur le train comme dans D-012 | 0,30 ; 0,54 ; 0,27 |
| F4 | `f4-nli-legal-bert-small` (`dc9ae866d5793e52`) | document 0,85 ; évidence 0,95 |
| F5 | bge-small-en-v1.5 + BM25 (RRF k = 60) ; `qwen3-vl:8b-instruct` (`70e58e37beb1`) | extractif 0,71 ; NLI 0,85 ; citation ≥ 15 caractères |
| Certitude | `calibration.json` (`04b1b305aef1c14d`) | affichage seulement (ECE mesuré, non réglé) |

### Métriques (fixées avant l'ouverture, mêmes définitions que sur la validation)
- **F2** (par famille, segments PDF, règle de chevauchement min(20, longueur) de D-006) : précision, rappel,
  F1 par segment ; **rappel par annotation** ; macro sur les familles ; **même échantillon de test** pour
  mots-clés, BM25, TF-IDF et modèle retenu (critère de recette 2). Confidentialité : mêmes mesures sur
  ContractNLI (rappel par évidence).
- **F4** : macro-F1 sur les 3 étiquettes (document, hypothèse) ; précision, rappel, F1 des évidences.
- **F5** : les 102 contrats de test sont **indexés** (segments, vecteurs : aucun apprentissage) ; recherche :
  rappel@1, @3, @5, @10 et MRR sur toutes les questions avec réponse ; réponse : **200 questions tirées avec
  la graine 0** parmi les questions des contrats de test (même procédure que la validation) : exactitude
  équilibrée, bonnes réponses, bonnes abstentions, réponses fausses parmi les réponses données, pour
  l'extractif et pour le RAG avec vérification NLI ; fidélité automatique (éléments critiques, D-026).
- **Calibration** : ECE et Brier des certitudes sur le test (mesure seulement).
- Intervalles de confiance à 95 % (bootstrap par contrat, 1 000 tirages, graine 0) pour les mesures
  principales.

### Règle « une seule fois, aucun réglage ensuite »
1. Les scripts d'évaluation finale sont **écrits, testés sur la validation et commités avant la
   signature** ; le commit est cité ci-dessous.
2. Après la signature : **une seule exécution**. Les résultats sont publiés **tels quels**
   (`docs/analyses/test_final.md`, MLflow), y compris s'ils sont moins bons que sur la validation.
3. **Aucun** modèle, seuil, prompt, paramètre de recherche ou choix de modèle ne change en fonction du
   test. Le test ne départage rien.
4. Si un **défaut technique** empêche l'exécution (plantage, fichier manquant), il est corrigé sans
   regarder les résultats, la correction est commitée et notée ici, et l'exécution est relancée ; toute
   relance est déclarée dans le rapport.
5. Si une **erreur de mesure** est découverte après coup, la correction et les deux résultats sont
   publiés ensemble ; aucun modèle n'est modifié.

### Scripts et contrôle (2026-11-30)
- **Script** : `evaluation/evaluation_finale.py`, commité au commit **`dd39cbf`** (avec
  `src/cg/datasets/preparer_segments_pdf.py`, dont la fonction `preparer_contrats` prépare le test de la même
  façon que la validation ; fichier de validation reproduit au bit près).
- **Verrous** : `--jeu test` exige `--ouvrir-test` **et** la ligne de signature ci-dessous remplie **et** des
  modèles conformes au gel ; pour le test, protocole complet obligatoire (toutes les parties, 200 questions).
  Vérifié : tentative sans signature → « Test FERMÉ » ; `tests/test_evaluation_finale.py` (3 tests).
- **Contrôle sur la validation** (`docs/analyses/evaluation_finale_val_controle.md`) : le protocole **retrouve
  exactement** les résultats publiés (F2 retenu : rappel par annotation 0,909 / 0,640 / 0,879 ; confidentialité
  F1 0,862 ; F4 macro-F1 0,717 ; recherche hybride BM25 rappel@5 0,602 ; RAG + NLI 0,560 ; extractif 0,480).
- **Exécution unique prévue**, après signature :
  `PYTHONPATH=src .venv/bin/python -u evaluation/evaluation_finale.py --jeu test --ouvrir-test`
  (durée estimée : environ 1 heure, dont l'import et l'indexation des 102 contrats de test).

### Signature
- Commit des scripts d'évaluation finale : **`dd39cbf`**
- **Décision d'ouverture : Sara Hajdaoui (Sara-hjd), le 2026-11-30**

### Exécution unique (2026-11-30)
- Signature commitée à 03:29:53 UTC (`008723f`), PR #21 fusionnée (`35bf76b`), puis **une seule exécution** :
  `PYTHONPATH=src caffeinate -i .venv/bin/python -u evaluation/evaluation_finale.py --jeu test --ouvrir-test`,
  de 03:30 à 03:52 UTC, **sans incident technique ni relance**.
- Résultats publiés tels quels : `docs/analyses/test_final.md` ; lecture : `docs/analyses/test_final_lecture.md`.
- **Le test est désormais consommé** : aucun réglage ne suivra.

---

## D-034 — Corpus personnel de contrats publics hors CUAD (démonstration et recette)

- **Date** : 2026-11-30
- **Statut** : **Acceptée (Sara, 2026-11-30)** : liste des 10 contrats validée

### Rôle et règles
Contrats **jamais vus** par les modèles, pour la démonstration et le critère de recette 1 (« ≥ 3
catégories retrouvées et surlignées dans un contrat inédit »). **Jamais utilisés pour régler quoi que ce
soit** (règles 2 et 3). Texte jamais commité (`data/raw/corpus_personnel/`) ; références et provenance dans
`docs/data_provenance.md` après validation.

### Critères (fixés avant la recherche)
Pièces jointes de type contrat commercial (EX-10) déposées sur EDGAR **à partir de 2022** (CUAD s'arrête à
des dépôts de 2020) ; société absente des 510 titres CUAD (vérifié pour toutes) ; types de contrats variés ;
au moins trois des quatre familles présentes ; longueur raisonnable pour une démonstration.

### Liste proposée (10 contrats ; contenu vérifié sur EDGAR le 2026-11-30)
| # | Titre | Sociétés | Dépôt (formulaire, pièce) | Type | Lien EDGAR | Intérêt pour la démonstration |
|---|---|---|---|---|---|---|
| 1 | Exclusive Distribution Agreement | Krispy Kreme Doughnut Corp. ; BakeMark USA LLC | 2022-05-11 (10-Q, EX-10.2) | Distribution exclusive | [lien](https://www.sec.gov/Archives/edgar/data/1857154/000185715422000072/exh102-distributioncontr.htm) | 4 familles ; durée jusqu'en 2028 + prolongations automatiques d'un an ; plafond de responsabilité ; montants caviardés « [***] » |
| 2 | LSG Microarray Supply Agreement + First Amendment | SomaLogic, Inc. ; Agilent Technologies, Inc. | 2022-03-29 (10-K, EX-10.34) | Fourniture + avenant | [lien](https://www.sec.gov/Archives/edgar/data/1837412/000162828022007711/a2021q4ex1034agilentsupply.htm) | Durée modifiée par avenant (3 ans → avril 2025) : bon cas d'alerte « durée » ; *contrat signé en 2019, déposé en 2022* |
| 3 | Master Services Agreement | Greenidge Generation Holdings Inc. ; Infinite Reality, Inc. | 2023-12-12 (8-K, EX-10.1) | Prestation de services (centre de données) | [lien](https://www.sec.gov/Archives/edgar/data/1844971/000162828023041278/ex101-greexirmasterservice.htm) | Non caviardé ; limitation de responsabilité « [TBD] » dans le bon de commande : test de prudence |
| 4 | Distribution Agreement (version 1) | QT Imaging Holdings, Inc. ; NXC Imaging (Canon Medical Systems USA) | 2024-06-25 (8-K, EX-10.1) | Distribution / revente | [lien](https://www.sec.gov/Archives/edgar/data/1844505/000184450524000030/qti_nxcdistributionagreeme.htm) | **V1** de la paire V1/V2 *(titre trouvé dans l'index EDGAR ; contenu à vérifier au téléchargement)* |
| 5 | Amended and Restated Distribution Agreement (version 2) | QT Imaging Holdings, Inc. ; NXC Imaging | 2024-12-12 (8-K, EX-10.1) | Distribution (version modifiée du n° 4) | [lien](https://www.sec.gov/Archives/edgar/data/1844505/000184450524000085/qti-nxcamendedandrestatedd.htm) | **V2** : remplace l'accord du 10 juin 2024 ; **seule paire de versions réelles** pour l'onglet V1/V2 ; non caviardé |
| 6 | Manufacturing Agreement | QT Imaging Holdings, Inc. ; Canon Medical Systems Corp. | 2025-03-31 (10-K, EX-10.46) | Fabrication sous contrat | [lien](https://www.sec.gov/Archives/edgar/data/1844505/000184450525000038/ex1046manufacturingagreeme.htm) | Plafond de responsabilité, confidentialité 3 ans après la fin, motifs de résiliation nombreux (changement de contrôle…) |
| 7 | Third Amended Contract Manufacturing Agreement | The Honest Company, Inc. ; Valor Brands LLC (Ontex) | 2024-03-08 (10-K, EX-10.20) | Fabrication et fourniture | [lien](https://www.sec.gov/Archives/edgar/data/1530979/000153097924000028/exhibit1020-ontex1124redac.htm) | Biens de consommation ; résiliation pour changement de contrôle ; « LIMITATION OF LIABILITY » explicite |
| 8 | Form of Mutual Nondisclosure Agreement | Trxade Health, Inc. (contrepartie en blanc) | 2022-04-01 (8-K, EX-10.3) | Accord de confidentialité (modèle) | [lien](https://www.sec.gov/Archives/edgar/data/1382574/000149315222008842/ex10-3.htm) | **NDA** court (≈ 2 700 mots) : famille confidentialité et onglet NLI (le modèle F4 est appris sur des NDA) ; durée de 5 ans après la dernière divulgation |
| 9 | Amended and Restated Manufacturing, Purchase and Supply Agreement | Eos Energy (HI-POWER, LLC) ; TETRA Technologies, Inc. | 2024-01-09 (8-K, EX-10.1) | Fabrication, achat et fourniture | [lien](https://www.sec.gov/Archives/edgar/data/1805077/000180507724000002/ex101tetraagreement.htm) | Plafond chiffré (10 M$) avec exceptions ; confidentialité renvoyant à un NDA séparé : bonne question « information insuffisante » |
| 10 | Exclusive Distribution Agreement | AVITA Medical Americas, LLC ; Stedical Scientific, Inc. | 2024-05-13 (10-Q, EX-10.1) | Distribution exclusive (dispositif médical) | [lien](https://www.sec.gov/Archives/edgar/data/1762303/000095017024058619/rcel-ex10_1.htm) | Durée de 5 ans renouvelable automatiquement par périodes de 5 ans ; 4 familles |

**Écartés** : candidats que je n'ai pas pu vérifier (NeoVolta, Bolt Projects, Solventum/3M : ces derniers,
très longs) ; documents financiers (crédits, fusions) et contrats de travail (hors périmètre « contrats
commerciaux »).

### Points pratiques à trancher
1. **Format** : les pièces EDGAR sont en **HTML**, pas en PDF. Proposition : conversion locale HTML → PDF
   (PyMuPDF), notée dans la provenance (le texte est identique ; la mise en page diffère de l'original).
2. **Téléchargement** : EDGAR refuse les téléchargements automatiques sans adresse de contact dans
   l'en-tête (politique de la SEC). Options : (a) Sara télécharge les 10 pages avec son navigateur
   (« Enregistrer sous ») dans `data/raw/corpus_personnel/` ; (b) téléchargement par script, avec une
   adresse de contact choisie par Sara dans l'en-tête des requêtes.
3. **Passages caviardés** (« [***] », n° 1, 2, 7, 9, 10) : gardés tels quels ; l'outil doit les citer sans
   rien inventer (bon test de prudence).

### Décision
**Liste des 10 contrats validée** (Sara, 2026-11-30), avec ces précisions :
- **n° 2** (SomaLogic / Agilent) : contrat **signé en 2019**, **déposé sur EDGAR en 2022** ; retenu car absent
  de CUAD et déposé après 2020.
- **n° 4** (QT Imaging / NXC, V1) : contenu à **vérifier après téléchargement** ; s'il ne convient pas,
  un remplaçant est proposé.
- **Téléchargement : option (b)** — téléchargement par script, avec une adresse de contact fournie par Sara dans
  l'en-tête des requêtes (politique de la SEC) ; l'adresse est rangée **uniquement** dans `.env`
  (variable `EDGAR_CONTACT`), jamais dans le code, les commits, le journal, la provenance ni les PR ;
  une requête toutes les quelques secondes.
- PDF **générés localement à partir du HTML d'EDGAR** ; provenance dans `docs/data_provenance.md`.
- **Ce corpus ne sert jamais à régler quoi que ce soit.**

---

## D-035 — Choix de l'interface (direction visuelle A et outils)

- **Date** : 2026-11-30
- **Statut** : **Acceptée (Sara, 2026-11-30)** pour la direction A et les outils ; valeurs des libellés de certitude à confirmer
- **Portée** : interface seulement. **Aucun modèle, aucun seuil, aucune logique d'évaluation** n'est concerné
  (gel D-031 ; `tests/test_gel.py` passe). L'API reçoit seulement des **champs d'affichage**.

### Direction visuelle
**A — sobre et institutionnelle** (choisie par Sara parmi 3 maquettes) : en-tête bleu nuit `#14213D`, fond
parchemin `#F6F4EF`, accent or `#B08D57` ; titres **Source Serif 4**, texte **Inter** ; angles nets.
Couleur fixe par famille : durée `#3159A3`, résiliation `#9B2C2C`, responsabilité `#B7791F`, confidentialité
`#227B50`. *Ajustement* : le bleu et le vert d'origine (`#3B5B92`, `#2F6B4F`) manquaient de saturation selon le
validateur de palette de la compétence « dataviz » ; légèrement saturés, ils passent toutes les vérifications
(séparation daltonisme vert / ocre ΔE 7,8 : tolérée car le nom et l'icône de la famille sont toujours affichés).
Sélection d'une clause : contour **or** épais (pas rouge, pour ne pas confondre avec la résiliation).

### Outils (versions exactes dans `frontend/package.json` et `package-lock.json`)
| Outil | Version | Rôle | Pourquoi |
|---|---|---|---|
| Tailwind CSS | 3.4.19 (+ PostCSS 8.5.34, Autoprefixer 10.7.1) | Mise en forme par classes utilitaires | Reconnu, léger à l'exécution, thème centralisé (`tailwind.config.js`) |
| lucide-react | 1.84.0 | Icônes | Libre (ISC), cohérent, une icône par fonction |
| @fontsource/inter, @fontsource/source-serif-4 | 5.3.0, 5.3.1 | Polices **locales** | Aucun appel à Google Fonts : démonstration hors ligne, pas de fuite de données |
| @playwright/test | 1.65.1 (outil de développement) | Captures d'écran et tests d'interface | Utilise Microsoft Edge installé (canal `msedge`) : pas de téléchargement de navigateur |
| Graphiques | — | Barres de la Synthèse en HTML / SVG simple | Une bibliothèque de graphiques serait disproportionnée pour 4 barres |
Composants écrits dans l'esprit shadcn/ui, **sans dépendance** supplémentaire (`frontend/src/components/ui.jsx`).

### Libellés de certitude (affichage seulement)
« **probable** » si la certitude calibrée (D-030) est ≥ 60 %, « **possible** » si ≥ 30 %, sinon « **à confirmer** » ;
pourcentage affiché en petit. Ces seuils d'**affichage** ne changent aucune décision : toute clause montrée a déjà
dépassé le seuil figé de sa famille (D-031). Une info-bulle explique pourquoi des clauses peu certaines sont
montrées (seuils choisis pour ne pas rater de clause ; chaque détection reste à vérifier).

### Mise en œuvre
- **Surlignage dessiné par l'interface** à partir des rectangles de D-028 (page rendue sans surlignage par
  l'API) : couleurs du thème, opacité légère, renforcement au survol, clic = sélection de la clause.
- **Champs d'affichage ajoutés à l'API** : nombre de clauses par famille dans `GET /contrats` ;
  `GET /contrats/{id}/pages` (dimensions, statut d'extraction) ; `GET /contrats/{id}/segments/{sid}`
  (rectangles d'un passage cité). Aucun calcul de modèle ajouté.
- **Écrans** : Accueil, Synthèse, Document, Clauses, Alertes, Questions, Hypothèse, Comparer, Historique ;
  états vides, squelettes de chargement, messages d'erreur, navigation au clavier, contrastes vérifiés.
- **Captures** : `npm run captures` → `docs/captures/` (**gardé en local**, ignoré par Git : les captures montrent
  des extraits de contrats publics ; à intégrer au rapport au cas par cas).
- **Tests d'interface** : `npm run test:e2e` (3 tests : affichage et filtre des clauses, clic vers la page,
  abstention affichée — réponse de l'API simulée).

### Décision
**Acceptée** (Sara, 2026-11-30) : direction A et outils listés. Les **valeurs** des libellés de certitude
(60 % et 30 %) sont **proposées** et restent **à confirmer par Sara** (affichage seulement).

---

## D-036 — Sessions par profil d'utilisateur : rôles, droits et tableau de bord administrateur

- **Date** : 2026-12-15
- **Statut** : **Acceptée (Sara, 2026-12-15)**, avec deux corrections (revue par l'analyste ; suppression du CV)
- **Origine** : demande de l'encadrant ; remplace le point 5 (authentification) de la séance précédente.
- **Portée** : application seulement (API, base, interface). **Aucun modèle, aucun seuil** n'est concerné
  (gel D-031 ; `tests/test_gel.py` doit passer). Le tableau de bord **affiche** des résultats déjà enregistrés
  (MLflow, `docs/analyses/test_final.md` et `data/processed/evaluation_finale_{val,test}.json`, registre `cg.gel`) ;
  il ne recalcule **rien** sur le test.

### Rôles et droits (vérifiés par l'API sur chaque route)
| Action | Analyste | Relecteur | Administrateur |
|---|---|---|---|
| Importer un contrat | ✅ (il en devient propriétaire) | ✅ | ❌ |
| Voir un contrat : document, clauses, alertes, questions, hypothèse, historique, export | ses contrats | ses contrats **et ceux de l'équipe** | ❌ (aucun contenu de contrat) |
| Comparer deux versions | si les deux contrats lui sont accessibles | idem | ❌ |
| Expliquer un terme (corpus explicatif) | ✅ | ✅ | ❌ |
| Marquer une clause ou une alerte « à vérifier » | ✅ sur ses contrats | ✅ | ❌ |
| Passer une clause ou une alerte à « vérifié » ou « rejeté » | ❌ | ✅ (ses contrats et ceux de l'équipe) | ❌ |
| Tableau de bord, comptes, traces | ❌ | ❌ | ✅ |
| Changer son propre mot de passe | ✅ | ✅ | ✅ |

- **Équipe** : une seule équipe par installation (tous les comptes). Limite assumée, notée dans les limites.
- **Contrat d'un autre** : l'API répond **404** (« introuvable »), pas 403, pour ne pas révéler son existence.
- **Administrateur et traces** : il voit les **métadonnées** des traces (date, compte, type, n° de contrat,
  durée, abstention, versions des modèles), **jamais** la question, les passages ni les citations.
- Garde-fous : un administrateur ne peut ni se désactiver ni retirer son propre rôle ; il reste toujours au moins
  un administrateur actif.

### Authentification et sécurité
- **Comptes en base** (`utilisateurs`) : nom d'utilisateur, rôle, actif, créé le, dernière connexion, dernière
  activité, empreinte du mot de passe. **Données minimales** : pas d'adresse e-mail.
- **Mots de passe** : **argon2id** (`argon2-cffi` 25.1.0, déjà présent dans le `.venv`, ajouté aux dépendances) ;
  ~~12~~ **10 caractères minimum** (amendement de Sara, 2026-12-15) ; jamais stockés ni journalisés en clair.
- **Sessions côté serveur** (`sessions`) : jeton aléatoire de 256 bits dans un **cookie HttpOnly, SameSite=Strict** ;
  la base ne garde que son empreinte SHA-256. Expiration : **30 min d'inactivité** et **8 h maximum** ;
  déconnexion = session révoquée ; désactivation ou changement de rôle = toutes ses sessions révoquées.
  Requêtes qui modifient : en-tête `Origin` vérifié (défense contre la falsification de requête).
- **Limite de tentatives** (`tentatives_connexion`) : 5 échecs en 15 min pour un nom (ou 20 pour une adresse)
  → blocage 15 min (HTTP 429). Message d'erreur identique que le nom existe ou non.
- **Aucun mot de passe dans le dépôt** : premier administrateur et comptes de démonstration créés par une commande
  (`python -m cg.comptes.creer_comptes`), mots de passe lus dans `.env` (clés vides dans `.env.example`).
- **Traçabilité des revues** (cahier des charges F6) : **chaque changement de statut** est ajouté à la table
  `decisions_revue` (ajout seul : qui, quand, cible, **ancien et nouveau statut**, note) ; la table `revues` garde
  le statut courant. Les exports (JSON, PDF) sont ajoutés aux traces (type `export`, sans contenu).
- **Contrats existants** : les contrats déjà importés sont attribués au **compte analyste de démonstration** ;
  les contrats CUAD restent hors de l'application. Le CV de Sara (n° 636, donnée personnelle, réimporté le
  2026-12-01 après la suppression du n° 461 le 2026-11-30) est **supprimé** de la base avec ses 14 traces et son
  PDF de `data/imports/` (2026-12-15) ; absent de tout fichier commité.

### Tableau de bord administrateur (5 sections)
1. **Qualité des modèles** : validation et test côte à côte avec IC à 95 %, comparaison des méthodes
   (mots-clés, BM25, TF-IDF, modèle retenu), calibration (ECE, Brier), courbes d'entraînement (MLflow) ;
   mention « test évalué une seule fois le 2026-11-30 (D-033) ».
2. **Registre du gel** : modèles, rôles, empreintes, seuils, paramètres du RAG ; voyant de conformité recalculé
   à la demande (empreintes des fichiers de `models/`).
3. **Utilisation** : contrats importés, questions, exports, taux d'abstention, temps de réponse moyen, revues
   (% validées / rejetées) — étiqueté « **indicateurs d'usage, non scientifiques** ».
4. **Utilisateurs** : liste (nom, rôle, dernière activité), création, désactivation, changement de rôle,
   réinitialisation du mot de passe ; « connecté » = session active avec activité depuis moins de 15 min.
5. **Journal et santé** : dernières traces (métadonnées), état de la base, de l'API et d'Ollama.
Graphiques en SVG écrits à la main (pas de nouvelle bibliothèque), palette vérifiée avec le validateur « dataviz ».

### Tests exigés
Analyste → contrat d'un autre : 404 ; analyste → « vérifié » ou « rejeté » : 403, « à vérifier » sur son contrat :
accepté et tracé (ancien et nouveau statut) ; analyste → route d'administration : 403 ; relecteur → gestion des
comptes : 403 ; session expirée (inactivité ou durée maximale) : 401 ; blocage après 5 échecs : 429 ;
**chaque route** de l'API exige un rôle, sauf `/sante` et `/auth/connexion` (test qui parcourt toutes les routes).
Playwright : connexion et écran principal de chaque rôle ; lint, build, pytest et `test_gel.py` au vert.

### Décision
**Acceptée** (Sara, 2026-12-15). Points validés tels que proposés : une seule équipe ; 404 pour le contrat d'un
autre ; métadonnées seulement dans les traces vues par l'administrateur ; mots de passe de démonstration générés
dans `.env`. Corrections de Sara : (1) l'analyste peut marquer « à vérifier » sur ses contrats, seul le relecteur
passe à « vérifié » ou « rejeté », chaque changement est tracé ; (2) le CV est supprimé de la base et des fichiers.

### Amendement (Sara, 2026-12-15)
- Longueur minimale des mots de passe ramenée de **12 à 10 caractères**, pour des mots de passe de démonstration
  choisis par Sara. Les mots de passe restent hachés (argon2id), la connexion reste bloquée après 5 échecs.
  Limite assumée : des mots de passe courts et prévisibles conviennent à une démonstration locale, pas à un usage réel.
- Comptes de démonstration renommés `analyste` et `relecteur` (au lieu de `analyste.demo` et `relecteur.demo`) ;
  l'administrateur de démonstration est `sara`. Mots de passe dans `.env` seulement.
- **Pas de blocage de 15 minutes pour les comptes administrateur** (Sara, 2026-12-15) : après 5 échecs, un analyste
  ou un relecteur reste bloqué 15 minutes ; un administrateur peut réessayer tout de suite. Ses échecs restent
  enregistrés (`tentatives_connexion`). Limite assumée : le compte le plus puissant n'est plus protégé contre les
  essais répétés de mots de passe ; acceptable en local, à rétablir avant tout déploiement réel.

---

## D-037 — Métriques par fonctionnalité dans le tableau de bord, selon le référentiel d'évaluation de l'encadrant

- **Date** : 2026-12-20
- **Statut** : **Acceptée (Sara, 2026-12-20)**

### Contexte
L'encadrant demande que la partie administrateur présente, **pour chaque fonctionnalité**, ses propres métriques,
la raison de leur choix et les meilleurs résultats obtenus, en suivant le « Référentiel d'évaluation » du modèle de
rapport de PFA (A : Machine Learning ; B : NLP, LLM, RAG ; C : application). Le tableau de bord de D-036 regroupait
tous les résultats dans une seule section « Qualité des modèles », sans les relier au référentiel.

### Décision
1. La section « Qualité des modèles » est **remplacée** par « **Fonctionnalités et métriques** » : une vue
   d'ensemble (correspondance avec le référentiel), puis une page par fonctionnalité F1 à F7. Chaque page contient :
   à quoi sert la fonctionnalité ; la ligne du référentiel et pourquoi ; les métriques choisies (définition, sens
   de variation, raison, limite) ; les résultats (baseline face au modèle retenu, validation face au test) ; les
   essais d'entraînement et le meilleur résultat ; la conformité au référentiel (métriques et éléments d'analyse :
   mesuré, calculé après coup, remplacé, non pertinent, non mesuré ou à faire) ; la lecture et les limites.
2. **Aucun graphique ne disparaît** : la comparaison validation / test, la comparaison des méthodes, la calibration
   et les courbes d'entraînement sont redistribuées dans les pages F2, F4 et F5.
3. **Sources** : les chiffres sont **lus** (fichiers de l'évaluation finale, `mlflow.db` en lecture seule, base de
   l'application) ; les rares chiffres absents de ces fichiers citent leur fichier d'analyse.
4. **Essais d'entraînement** : affichés avec leur jeu (validation, dev ContractNLI, ou train pour un réglage) et la
   mention qu'ils ne sont **jamais mesurés sur le test**.
5. **F3** : les 41 alertes sur 47 paires de la règle v1 sont affichées à côté de la référence « toujours alerter »
   (47 sur 47), avec la mention qu'**aucune qualité n'est mesurée** tant que les annotations de Sara et d'Ilyas ne
   sont pas faites.
6. **Calculs faits après le test** (Sara, 2026-12-20) :
   - **latence p50 / p95** du RAG, calculée à partir des durées par question déjà enregistrées
     (`evaluation_finale_{val,test}_reponses.jsonl`) ; de même, la répartition des issues du RAG (champ « raison ») ;
   - **matrice de confusion et PR-AUC de F2** : **non calculables**. Les scores et prédictions du test n'ont pas
     été sauvegardés (`evaluation/evaluation_finale.py` n'écrit que les agrégats), et la matrice ne se déduit pas
     de la précision et du rappel (l'effectif des positifs par segment n'est pas enregistré). Rien n'est relancé ;
     l'absence est expliquée dans la page F2.

### Règle
**Tout calcul fait après le test sur des résultats enregistrés est descriptif, étiqueté comme tel, et ne sert à
aucun réglage.** Mention affichée : « Calculé après coup le 2026-12-20 à partir des résultats enregistrés de
l'évaluation finale ; n'a servi à aucun réglage. »

### Ce qui ne change pas
Aucun modèle, seuil ni fichier de résultats n'est modifié (empreintes relevées avant et après ; `test_gel.py` au
vert). Le jeu de test n'est pas rouvert.

---

## D-038 — Questions F5 : 25 questions dont 10 sans réponse (cahier PFA-13)

- **Date** : 2027-01-01
- **Statut** : **Proposée** (demande de Sara, 2027-01-01 ; répartition choisie par Sara ; à confirmer par l'encadrant)

### Contexte
Le cahier « PFA-13 / ClauseScope » (`Cahiers_des_charges_PFA_IADB.pdf`, p. 28-29, EMSI / IADB, PFA 2026-2027)
décrit un sujet très proche du nôtre. Sa section 05 demande : « constituer 25 requêtes et 10 questions sans
réponse ; test de robustesse rédactionnelle ». Notre guide (`docs/annotation/GUIDE_F5_QUESTIONS.md`, version 2)
prévoyait 25 questions dont **au moins 8** sans réponse sur un contrat et 1 définition sans réponse. Aucune
question n'a encore été écrite : changer la répartition ne coûte rien.

C'est un **troisième** cahier de référence, à côté du cahier ContractGuardian et du cahier technique « 360 »
(D-021, toujours en attente de l'encadrant).

### Options
1. **25 questions dont 10 sans réponse, 5 définitions gardées** : 20 questions sur un contrat (11 avec réponse,
   9 sans) et 5 définitions (4 avec, 1 sans).
   - ➕ Répond à la lecture la plus directe du cahier ; le mode « Expliquer un terme » (D-027) reste évalué par
     des questions humaines ; le travail d'annotation ne change pas.
   - ➖ Seulement 11 questions sur un contrat avec réponse : les mesures avec réponse reposent sur peu de cas.
2. **25 questions sur un contrat dont 10 sans réponse**, sans définitions.
   - ➕ Plus de questions sur les contrats.
   - ➖ Le mode explicatif n'est plus évalué par des questions humaines.
3. **35 questions** (25 avec réponse + 10 sans réponse), autre lecture possible du cahier.
   - ➕ Plus de cas avec réponse.
   - ➖ 10 questions de plus à écrire et à vérifier.

### Proposition
**Option 1** (choisie par Sara). La phrase du cahier est ambiguë (« 25 requêtes et 10 questions sans
réponse ») : la lecture retenue, « 25 dont 10 », est à **confirmer par l'encadrant**. Si la lecture « 35 »
est retenue, il suffit d'ajouter 10 questions avec réponse sans rien défaire.

### Mise en œuvre (faite, réversible)
`docs/annotation/GUIDE_F5_QUESTIONS.md` passe en version 3 (tableau 11 + 9 + 4 + 1). Aucun code ne dépend de
cette répartition.

### Compléments PFA-13 préparés dans la même séance (sans décision nouvelle)
- Longueur des clauses par famille et par catégorie (train + validation) : `evaluation/rapport_longueur_clauses.py`.
- Test de robustesse rédactionnelle (validation, descriptif selon D-037) : 30 questions, deux variantes
  chacune **écrites par Sara et Ilyas** (`docs/annotation/GUIDE_F5_ROBUSTESSE.md`).

### Décision
*En attente.*
