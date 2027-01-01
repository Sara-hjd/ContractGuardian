# 9. Longueur des clauses annotées (analyse exploratoire, cahier PFA-13)

**Statut** : analyse **descriptive** des données d'entraînement et de validation (D-037). Aucun modèle,
seuil ni résultat n'a changé. Le jeu de **test n'est pas mesuré** : le script ne garde que les
annotations des contrats train et validation, et s'arrête si une annotation du test passait le filtre (D-033).

- **Source** : CUAD v1 (`data/raw/`), découpage `data/splits/` (D-005), contrats **train + validation**.
- **Familles** : durée (5 catégories), résiliation (2), responsabilité (2). La **confidentialité**
  n’existe pas dans CUAD (D-002) ; elle vient de ContractNLI, où l’unité est une phrase, donc elle n'est pas
  mesurée ici.
- **Unité** : une annotation CUAD = un passage surligné par les annotateurs de CUAD.
- **Tokens** : tokeniseur de Legal-BERT small (le modèle de F2, D-012), **sans** les tokens spéciaux
  `[CLS]` et `[SEP]`. La limite du modèle est de **256 tokens** par segment (D-012).
- **Script** : `PYTHONPATH=src .venv/bin/python evaluation/rapport_longueur_clauses.py` (≈ 1 min).
- **Sorties** : `09_longueur_clauses.csv` (commité) ; figure `images/09_longueur_clauses.png` (locale).

## Par famille

| Famille | Clauses | Contrats | Caractères : médiane [Q1 – Q3] ; max | Tokens : médiane [Q1 – Q3] ; max | > 256 tokens |
|---|---:|---:|---|---|---:|
| durée | 1 413 | 400 | 85 [17 – 224] ; 2 586 | 18 [4 – 45] ; 480 | 0,21 % (3) |
| résiliation | 573 | 236 | 288 [160 – 491] ; 2 063 | 56 [31 – 96] ; 397 | 3,14 % (18) |
| responsabilité | 705 | 231 | 335 [211 – 507] ; 1 887 | 66 [41 – 100] ; 379 | 0,85 % (6) |
| **3 familles** | **2 691** | **402** | 200 [54 – 361] ; 2 586 | 39 [13 – 71] ; 480 | **1,00 % (27)** |

## Par catégorie CUAD

| Catégorie | Famille | Clauses | Tokens : médiane [Q1 – Q3] ; max | > 256 tokens |
|---|---|---:|---|---:|
| Agreement Date | durée | 383 | 4 [4 – 7] ; 48 | 0 |
| Effective Date | durée | 363 | 6 [4 – 16] ; 144 | 0 |
| Expiration Date | durée | 384 | 39 [27 – 59] ; 304 | 1 |
| Renewal Term | durée | 179 | 55 [36 – 68,5] ; 480 | 2 |
| Notice Period To Terminate Renewal | durée | 104 | 58 [41 – 70] ; 221 | 0 |
| Termination For Convenience | résiliation | 205 | 32 [22 – 52] ; 397 | 2 |
| Post-Termination Services | résiliation | 368 | 72,5 [46 – 119] ; 379 | 16 |
| Cap On Liability | responsabilité | 554 | 63 [38,25 – 94] ; 379 | 5 |
| Uncapped Liability | responsabilité | 151 | 82 [55,5 – 114,5] ; 341 | 1 |

Les caractères (minimum, quartiles, maximum, moyenne) de chaque catégorie sont dans le CSV.

## Figure

![Longueur des clauses par famille](images/09_longueur_clauses.png)

Boîtes à moustaches des longueurs en tokens, échelle logarithmique ; la ligne rouge marque 256 tokens.

## Lecture

1. **Deux profils dans la famille durée.** Les dates (Agreement Date, Effective Date) sont très courtes
   (médiane 4 à 6 tokens) : ce sont des dates seules, pas des phrases. Les autres catégories de la famille
   (expiration, renouvellement, préavis) sont des phrases de 40 à 60 tokens. D'où l'écart entre Q1 (4) et
   Q3 (45) pour la famille.
2. **Résiliation et responsabilité sont plus longues** (médianes 56 et 66 tokens) : ce sont des clauses
   complètes, souvent avec des exceptions.
3. **La limite de 256 tokens touche peu de clauses** : 27 sur 2 691 (1,0 %). La catégorie la plus
   concernée est Post-Termination Services (16 clauses, 4,35 %). Pour ces clauses, un segment de 256 tokens
   ne contient qu'une partie de la clause ; c'est une limite à citer dans le rapport, pas un problème
   général.
4. **Ce que cette analyse ne dit pas** : elle mesure les passages annotés, pas les segments découpés dans
   les PDF (voir `03_reglages.md`, section 1, pour la segmentation) ; et elle ne dit rien sur la qualité des
   prédictions selon la longueur.
