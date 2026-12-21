# Effet des réglages déjà mesurés

**Statut** : ce sont des chiffres **déjà enregistrés**, rassemblés ici. Rien n'est réentraîné ni réglé.
Une seule partie est recalculée : la courbe couverture / erreur du seuil d'abstention. Elle est refaite à
partir des réponses déjà collectées sur le **train**, et contrôlée sur le run MLflow de D-025.
**Script** : `evaluation/rapport_reglages.py`.
**Fichiers** : `03_reglages.csv` (67 lignes, chacune avec sa source), `03_seuil_abstention_train.csv`,
images locales `images/03_rappel_at_k.png` et `images/03_courbe_abstention_train.png`.

## 1. Segmentation des PDF (D-008) et fusion des fragments courts (D-008, option 3)

**a. Texte brut ou blocs PyMuPDF** : 408 contrats de train + validation (source : `docs/decisions.md`
D-008, script `evaluation/comparer_segmentation_pdf.py`).

| Mesure | PDF « texte » | PDF « blocs » (retenu) |
|---|---|---|
| Segments | 44 996 | 96 244 |
| Longueur médiane (caractères) | 148 | 83 |
| Segments au plafond (≥ 1 400 caractères) | 18,8 % | **2,0 %** |
| Annotations entières dans un seul segment | 89,1 % | **92,0 %** |

**b. Fusion des fragments courts**, mesurée avec la baseline TF-IDF sur la validation CUAD (source :
MLflow `F2-extraction-segments-pdf`, `docs/analyses/baseline_segments_pdf_val.md`).

| Configuration | Segments val. | Macro-F1 par segment | Macro rappel par annotation |
|---|---|---|---|
| TF-IDF appris sur le texte CUAD, évalué sur les blocs | 11 465 | 0,6429 | 0,7187 |
| **Blocs, sans fusion (retenu, D-011)** | 11 465 | 0,6556 | **0,7237** |
| Fusion des segments < 20 caractères | 9 548 | 0,6573 | 0,7205 |
| Fusion < 40 caractères | 8 610 | 0,6655 | 0,7199 |
| Fusion < 80 caractères | 7 687 | 0,6686 | 0,7228 |

**Lecture** : la fusion fait monter le F1 *par segment*, mais elle change aussi le nombre de segments, donc
ces F1 ne se comparent pas. Le **rappel par annotation**, lui, ne dépend pas du découpage, et il ne bouge
pas (0,720 à 0,724, soit 1 ou 2 annotations par famille). La version la plus simple a donc été gardée.

## 2. Méthode de recherche et top-k (F5)

Validation CUAD : 809 questions avec réponse, 61 contrats (source : `data/processed/evaluation_finale_val.json`,
`docs/analyses/recherche_bm25_val.md`). Rien n'est réglé : BM25 k1 = 1,2 et b = 0,75 sont fixés d'avance,
et la fusion RRF utilise k = 60.

| Recherche | rappel@1 | rappel@3 | rappel@5 | rappel@10 | MRR |
|---|---|---|---|---|---|
| Mots : texte intégral PostgreSQL (`ts_rank_cd`) | 0,208 | 0,417 | 0,518 | 0,638 | 0,334 |
| Mots : BM25 | 0,347 | 0,519 | 0,585 | 0,672 | 0,447 |
| Sens : embeddings (bge-small) | 0,313 | 0,468 | 0,543 | 0,642 | 0,411 |
| Hybride : PostgreSQL + embeddings (avant D-024) | 0,323 | 0,503 | 0,586 | 0,682 | 0,433 |
| **Hybride : BM25 + embeddings (retenu, D-024)** | **0,368** | **0,532** | **0,602** | **0,696** | **0,469** |

**Lecture** : le top-k suit le schéma attendu (plus k est grand, plus le rappel monte), mais le gain
ralentit. Pour la recherche retenue, on passe de 0,368 à k = 1, à 0,602 à k = 5, puis à 0,696 à k = 10.
Le RAG donne **5 passages** au LLM, donc le rappel@5 (0,602) borne ce qu'il peut citer. L'hybride
BM25 + embeddings est le meilleur sur les cinq mesures.

**Non mesuré** : la recherche n'a utilisé **qu'un seul modèle d'embeddings** (bge-small-en-v1.5, D-015) ;
aucun autre modèle n'a été comparé. Le **nombre de passages donnés au LLM** (5) n'a pas été modifié pour
voir son effet sur les réponses : seul le rappel@k de la recherche est mesuré.

## 3. Poids des exemples positifs du Transformer F2 (D-012)

Validation CUAD (source : MLflow `F2-transformer`, `docs/analyses/transformer_f2_val.md`).

| Variante | F1 durée | F1 résiliation | F1 responsabilité | Macro-F1 | Macro rappel par annotation |
|---|---|---|---|---|---|
| Poids = négatifs / positifs (≈ 100) | 0,6732 | 0,3444 | 0,5017 | 0,5064 | 0,7862 |
| ≈ 100, grille de seuils élargie | 0,6779 | 0,3444 | 0,5699 | 0,5307 | 0,7169 |
| **Poids = racine du rapport (≈ 10, retenu)** | **0,7324** | **0,4727** | **0,6699** | **0,6250** | 0,7734 |

**Lecture** : un poids trop fort pousse le modèle à dire « oui » trop souvent. En résiliation, cela donne
156 fausses alertes pour 52 justes (analyse du 2026-11-23). Élargir la grille des seuils ne corrige pas le
problème. Avec la racine, le macro-F1 gagne 0,12, pour un rappel par annotation presque égal.

## 4. Seuil d'abstention du RAG (D-025)

Train : 200 questions de réglage (60 contrats, graine 0, 65 avec réponse). Les réponses de
`qwen3-vl:8b-instruct` ont été collectées le 2026-11-26. Le critère A (exactitude équilibrée maximale ;
en cas d'égalité, le seuil le plus élevé) a été accepté **avant** le calcul. Source :
`data/processed/rag_reglage_train_hybride_bm25.jsonl`, recalculé ; le contrôle sur le run MLflow
`seuil-abstention-rag-train-hybride_bm25-critereA` est passé.

| Seuil NLI | Couverture | Erreur | Exactitude équilibrée |
|---|---|---|---|
| sans NLI | 0,440 | 0,750 | 0,4915 |
| 0,50 (D-017, avant réglage) | 0,275 | 0,673 | 0,5459 |
| 0,75 | 0,230 | 0,630 | 0,5641 |
| 0,80 | 0,215 | 0,605 | 0,5678 |
| **0,85 (retenu)** | **0,195** | **0,590** | **0,5712** |
| 0,90 | 0,165 | 0,606 | 0,5519 |
| 0,95 | 0,125 | 0,560 | 0,5513 |

Le tableau complet, de 0,05 à 0,95 par pas de 0,05, est dans `03_seuil_abstention_train.csv`.

**Lecture** :
- **Couverture** : la part des questions auxquelles le RAG répond.
- **Erreur** : la part des réponses données qui sont fausses.
- Monter le seuil fait répondre moins souvent, mais l'erreur ne baisse que lentement (0,750 sans NLI,
  0,590 à 0,85).
- Entre 0,35 et 0,95, l'exactitude équilibrée varie peu (0,546 à 0,571). Sur 200 questions, une partie de
  ces écarts vient du hasard.
- Appliqué tel quel à la validation, le seuil 0,85 donne une exactitude équilibrée de 0,560.
