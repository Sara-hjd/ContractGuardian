# Résultats publiés de référence : CUAD et ContractNLI

Extraits relevés directement dans le texte des articles téléchargés (PDF lus page par page,
tableaux vérifiés sur une image de la page). Les nombres sont recopiés **tels qu'imprimés**
(format décimal de l'article conservé : « 38.1 », « .885 »). Les noms de modèles et de métriques
sont laissés en anglais.

Convention : « p. X » désigne le numéro de page **du fichier PDF** (1 = première page du fichier).

---

## 1. CUAD

### Référence

- **Auteurs** : Dan Hendrycks, Collin Burns, Anya Chen, Spencer Ball
- **Année** : 2021
- **Titre** : *CUAD: An Expert-Annotated NLP Dataset for Legal Contract Review*
- **Publication** : 35th Conference on Neural Information Processing Systems (NeurIPS 2021),
  Track on Datasets and Benchmarks (mention en bas de la p. 1)
- **arXiv** : 2103.06268, **version v2** (8 novembre 2021), fichier `https://arxiv.org/pdf/2103.06268`
  (en-tête du PDF : « arXiv:2103.06268v2 [cs.CL] 8 Nov 2021 »). 15 pages.
- Pour ce PDF, la numérotation imprimée en bas de page coïncide avec celle du fichier.

### Taille du jeu de données (telle qu'écrite dans l'article)

| Fait | Valeur imprimée | Source |
|---|---|---|
| Nombre de contrats | « CUAD contains 510 contracts » | §3 « Dataset Statistics », p. 4 ; total « 510 » de la Table 3, p. 12 |
| Nombre de clauses annotées | « 13101 labeled clauses » | §3 « Dataset Statistics », p. 4 |
| Formulation arrondie | « over 13,000 annotations » / « more than 13,000 expert annotations » | Résumé p. 1 ; §1 p. 2 |
| Nombre de catégories d'étiquettes | « 41 label categories » | §1 p. 2 ; §3 « Labels » p. 4 ; Tables 4 et 5, p. 14-15 |
| Nombre de types de contrats | « 25 different types » | §3 p. 4 ; Table 3 p. 12 |
| Nombre de pages relues | « each of the 9283 pages were reviewed at least 4 times » | §1 p. 2 |
| Part du texte annotée | « Labeled clauses make up about 10% of each contract on average » ; « only about 0.25% each contract is highlighted for each label » | §3 p. 4 |
| Source des contrats | EDGAR (U.S. Securities and Exchange Commission) | §3 « Contract Sources », p. 5 |
| Découpage | « 80% of the contracts make up the train set and 20% make up the test set » (tirage aléatoire) ; petit jeu de validation mis de côté dans des expériences préliminaires pour la recherche d'hyperparamètres | §4.1 « Training », p. 6 |
| Formation des annotateurs | « 70-100 hours » de formation ; plus de 100 pages de règles d'annotation | §1 p. 2 ; §3 p. 5 |

Remarque : le comptage des catégories dans les Tables 4 (25 catégories) et 5 (16 catégories),
p. 14-15, donne bien 41. La catégorie *Price Restriction* n'a aucun exemple dans le jeu de test
(« performance for that class was ignored in this paper », Annexe A.1, p. 11) ; les figures par
catégorie (Figures 4 et 8) n'en montrent donc que 40.

### Métriques définies (§4.1 « Metrics », p. 5-6)

- **Précision / rappel** : « Precision is the fraction of examples selected as important that are
  actually important, while recall is the fraction of examples that are actually important that were
  selected as important » (p. 5).
  *En clair : la précision est la part des passages surlignés par le modèle qui sont vraiment
  pertinents ; le rappel est la part des passages pertinents que le modèle a bien surlignés.*
- **AUPR** (« Area Under the Precision Recall curve ») : aire sous la courbe précision-rappel obtenue
  en faisant varier le seuil de confiance (p. 6).
  *En clair : un seul nombre qui résume la qualité du modèle sur tous les seuils de confiance possibles.*
- **Precision @ 80% Recall** (écrit « Precision@ 80% Recall » dans la Table 2) : précision du modèle
  quand le seuil est réglé pour atteindre 80 % de rappel (p. 6).
  *En clair : quand le modèle retrouve 80 % des clauses pertinentes, quelle part de ce qu'il surligne
  est juste.*
- **Precision @ 90% Recall** : même chose avec un rappel de 90 % (p. 6).
  *En clair : même mesure, mais en exigeant de retrouver 90 % des clauses pertinentes.*
- **Règle d'appariement** : une prédiction correspond à une annotation si le coefficient de Jaccard
  entre les ensembles de mots vérifie « 0.5 ≤ J(A, B) » (mots en minuscules, ponctuation retirée,
  découpage aux espaces), p. 6.
  *En clair : une prédiction compte comme juste si au moins la moitié des mots (sur l'union des deux
  passages) sont communs avec le passage annoté.*
- Exception (Annexe A.1, p. 10-11) : pour l'étiquette *Parties*, une prédiction est aussi comptée
  juste si le passage annoté est une sous-chaîne du passage prédit.
- Interprétation donnée par les auteurs (p. 6) : « having a precision of about 30% at this recall
  level means that a lawyer would need to read through about 2 irrelevant clauses for every 1 relevant
  clause selected as important by the model. »

### Résultats principaux

**Source : Table 2, p. 6 (numérotation du PDF arXiv v2)** — « Results of NLP models on CUAD »

| Model | AUPR | Precision@ 80% Recall | Precision@ 90% Recall |
|---|---|---|---|
| BERT-base | 32.4 | 8.2 | 0.0 |
| BERT-large | 32.3 | 7.6 | 0.0 |
| ALBERT-base | 35.3 | 11.1 | 0.0 |
| ALBERT-large | 34.9 | 20.9 | 0.0 |
| ALBERT-xlarge | 37.8 | 20.5 | 0.0 |
| ALBERT-xxlarge | 38.4 | 31.0 | 0.0 |
| RoBERTa-base | 42.6 | 31.1 | 0.0 |
| RoBERTa-base + Contracts Pretraining | 45.2 | 34.1 | 0.0 |
| RoBERTa-large | 48.2 | 38.1 | 0.0 |
| DeBERTa-xlarge | 47.8 | 44.0 | 17.8 |

Les valeurs sont des pourcentages (la légende écrit « 44.0% Precision @ 80% Recall »).
Point à noter : le meilleur **AUPR** est celui de RoBERTa-large (48.2), alors que la meilleure
**Precision@ 80% Recall** et la meilleure **Precision@ 90% Recall** sont celles de DeBERTa-xlarge ;
la légende de la Table 2 et le §4.2 désignent DeBERTa-xlarge comme « best ».

### Autres résultats chiffrés écrits dans le texte

| Observation | Texte de l'article | Source |
|---|---|---|
| Meilleur modèle | « DeBERTa attains an AUPR of 47.8%, a Precision at 80% Recall of 44.0%, and a Precision at 90% Recall of 17.8%. » | §4.2, p. 7 |
| Pré-entraînement sur des contrats | RoBERTa-base pré-entraîné sur « approximately 8GB of unlabeled contracts » (EDGAR) ; « increases AUPR by only about 3% » | §4.2 « Contracts Pretraining », p. 7 |
| Par catégorie (DeBERTa-xlarge) | « some close to the ceiling of 100% AUPR and others much lower at only around 20% AUPR » | §4.2 « Performance by Category », p. 7 |
| Taille du modèle (ALBERT) | de « ALBERT-base-v2 at 11 million parameters » à « ALBERT-xxlarge-v2 at 223 million parameters » ; « more than 20 times more parameters [...] it only performs around 3% percent better » | §4.2, p. 7-8 |
| Taille du modèle (BERT, RoBERTa) | « BERT-base (32.4%) to BERT-large (32.3%) » ; « RoBERTa-base (42.6%) [...] RoBERTa-large (48.2%) » | p. 8 |
| Quantité de données (RoBERTa-base) | entraînement sur 3 %, 10 %, 30 % et 100 % des contrats d'entraînement ; « increasing the amount of data by an order of magnitude increases performance from 27.6% to 42.6%, a 15% absolute difference » | §4.2 « Performance as a Function of Training Data », p. 8 ; Figure 6 |
| Écart entre modèles | « the best model (DeBERTa-xlarge) has an AUPR that is 15.4% higher (in absolute terms) than that of the worst model in terms of AUPR » | p. 8 |
| Évolution BERT → DeBERTa | « a BERT model from 2018 attains 8.2% while a DeBERTa model from 2021 attains 44.0% » (Precision @ 80% Recall) | §1, p. 2 |
| Déséquilibre des données | « More than 99% of the features generated from applying a sliding window to each contract do not contain any of the 41 relevant labels » | §4.1 « Training », p. 6 |

**Non relevable de façon fiable** : les scores **par catégorie** ne sont donnés que sous forme de
graphiques en barres (Figure 4, p. 7 : AUPR de DeBERTa-xlarge par catégorie ; Figure 8, p. 11 :
Precision @ 80% Recall par catégorie). Aucune valeur numérique n'y est imprimée ; elles ne sont donc
pas recopiées ici. Seul l'ordre des catégories de l'axe est lisible (de *Covenant Not To Sue*, en haut,
à *Governing Law*, en bas) ; l'article ne dit pas explicitement dans quel sens il est trié.

**Incohérence interne de l'article** : le texte p. 7 annonce les AUPR par catégorie « in Figure 8 »,
alors que la figure des AUPR par catégorie est la **Figure 4** (p. 7) ; la Figure 8 (p. 11) montre la
Precision @ 80% Recall.

---

## 2. ContractNLI

### Référence

- **Auteurs** : Yuta Koreeda, Christopher D. Manning
- **Année** : 2021
- **Titre** : *ContractNLI: A Dataset for Document-level Natural Language Inference for Contracts*
- **Publication** : Findings of the Association for Computational Linguistics: EMNLP 2021,
  pages 1907–1919, 7-11 novembre 2021
- **Version utilisée** : **ACL Anthology**, `https://aclanthology.org/2021.findings-emnlp.164.pdf` (13 pages).
- **arXiv** : 2110.01799, seule version existante **v1** (5 octobre 2021), également téléchargée.
  Le texte extrait des deux PDF est identique, à l'exception des en-têtes (mention Findings et numéros
  de page des actes dans la version Anthology, mention arXiv dans l'autre). Les deux fichiers ont
  13 pages et la même pagination de fichier.
- Correspondance des pages : p. X du fichier = page (1906 + X) des actes (p. 1 = 1907, p. 6 = 1912).

### Définition de la tâche (§2.1, p. 2)

Étant donné un contrat et un ensemble d'hypothèses (une phrase chacune), le système doit :

1. **Natural language inference (NLI)** : « Document-level three-class classification (one of
   ENTAILMENT, CONTRADICTION or NOTMENTIONED) ».
   *En clair : pour chaque hypothèse, dire si le contrat la confirme, la contredit ou n'en parle pas.*
2. **Evidence identification** : « Multi-label binary classification over spans, where a span is a
   sentence or a list item within a sentence. This is only defined when NLI label is either
   ENTAILMENT or CONTRADICTION. »
   *En clair : désigner les phrases (ou éléments de liste) du contrat qui justifient la réponse.*

Type de contrats : uniquement des accords de confidentialité (« non-disclosure agreements (NDAs) »),
§2.1 p. 2. Les hypothèses sont **fixes** pour tous les contrats, y compris le test (p. 2).

### Taille du jeu de données

| Fait | Valeur imprimée | Source |
|---|---|---|
| Nombre de documents | « 607 annotated contracts » / « a total of 607 documents » | Résumé p. 1 ; §2.3 p. 3 |
| Nombre d'hypothèses | « 17 hypotheses » | §2.2 p. 3 ; Table 10 p. 12 |
| Proportions du découpage | « 70:10:20 stratified by their formats » | §2.3 p. 3 |
| Moyenne de spans par document | « 77.8 spans » | §2.3 p. 3 ; Table 2 |
| Longueur moyenne d'un document | 2,254.3 tokens (Table 2) ; « 2,254.0 » dans le texte | Table 2 et §2.3, p. 3 |
| Documents plus longs que la limite de BERT (512 tokens) | « 86% of documents » | §2.3 p. 3 |
| Sources | moteurs de recherche Internet et EDGAR | §2.2 p. 2 ; Annexe A.1 p. 11 |

**Source : Table 1, p. 3 (PDF ACL Anthology ; p. 1909 des actes)** — « Data split »

| Format | Source | Train | Development | Test | Total |
|---|---|---|---|---|---|
| Plain Text | EDGAR | 83 | 12 | 24 | 119 |
| HTML | EDGAR | 79 | 11 | 23 | 113 |
| PDF | Search engines | 261 | 38 | 76 | 375 |
| Total | | 423 | 61 | 123 | 607 |

**Source : Table 2, p. 3 (PDF ACL Anthology ; p. 1909 des actes)** — « Basic statistics of the training dataset »

| | Number per a document : Average | Min. | Max. | Tokens per an instance : Average | Min. | Max. |
|---|---|---|---|---|---|---|
| Paragraph | 43.7 | 9 | 248 | 52.8 | 1 | 1209 |
| Span | 77.8 | 18 | 354 | 29.5 | 1 | 289 |
| Token | 2,254.3 | 336 | 11,503 | — | — | — |

**Source : Figure 2, p. 3 (PDF ACL Anthology)** — « The NLI label distribution » (nombres imprimés
dans les barres, lus sur l'image de la page)

| # | Hypothèse (titre) | Not mentioned | Contradiction | Entailment |
|---|---|---|---|---|
| 1 | Explicit identification | 220 | 112 | 91 |
| 2 | None-inclusion of non-technical information | 91 | 309 | 23 |
| 3 | Inclusion of verbally conveyed information | 149 | 4 | 270 |
| 4 | Limited use | 52 | 7 | 364 |
| 5 | Sharing with employees | 65 | 13 | 345 |
| 6 | Sharing with third-parties | 53 | 111 | 259 |
| 7 | Notice on compelled disclosure | 147 | (aucune barre) | 276 |
| 8 | Confidentiality of Agreement | 262 | 2 | 159 |
| 9 | No reverse engineering | 363 | 1 | 59 |
| 10 | Permissible development of similar information | 160 | (aucune barre) | 263 |
| 11 | Permissible acquirement of similar information | 112 | (aucune barre) | 311 |
| 12 | No licensing | 96 | (aucune barre) | 327 |
| 13 | Return of confidential information | 241 | 1 | 181 |
| 14 | Permissible copy | 256 | 76 | 91 |
| 15 | No solicitation | 330 | (aucune barre) | 93 |
| 16 | Survival of obligations | 112 | 11 | 300 |
| 17 | Permissible post-agreement possession | 111 | 194 | 118 |

Calcul fait à partir de ces nombres (il n'est **pas** écrit dans l'article) : chaque ligne totalise
423, c'est-à-dire le nombre de documents du **train** (Table 1). La figure porte donc vraisemblablement
sur le seul jeu d'entraînement, mais la légende ne le précise pas. Totaux sur les 17 hypothèses :
Not mentioned 2820, Contradiction 841, Entailment 3530, soit 7191 paires document-hypothèse
(= 423 × 17). L'article ne donne pas le nombre total de paires sur les 607 documents.

Texte de l'article sur cette distribution (§2.3, p. 3) : « ENTAILMENT and NOTMENTIONED occupy a
significant ratio of the dataset, but around half of the hypotheses contain both ENTAILMENT and
CONTRADICTION. »

### Métriques (§4.2 « Experiment Settings », p. 5)

Citation : « For evidence identification, we report mean average precision (mAP) that is micro
averaged over labels. We also report precision at recall 0.8 (P@R80) that is micro averaged over
documents and labels. [...] For NLI, we report accuracy, a F1 score for contradiction (F1 (C)) and for
entailment (F1 (E)). We micro average these scores over documents and then macro average over labels.
This is to avoid the label imbalance to cancel out with micro averaging and the results to appear too
optimistic. »

- **mAP** (mean average precision, preuves) : *en clair, mesure si les phrases justificatives
  correctes sont classées en tête de la liste proposée par le modèle.*
- **P@R80** (precision at recall 0.8, preuves) : *en clair, la précision obtenue quand le seuil est
  réglé pour retrouver 80 % des phrases justificatives (métrique reprise de CUAD).*
- **Acc.** (accuracy, NLI) : *en clair, la part des paires contrat-hypothèse dont l'étiquette
  (Entailment / Contradiction / NotMentioned) est correcte.*
- **F1 (C)** : *en clair, le F1 (moyenne harmonique de la précision et du rappel) calculé sur la seule
  classe Contradiction.*
- **F1 (E)** : *en clair, le même F1 calculé sur la seule classe Entailment.*

À noter :
- L'article **ne donne pas de F1 pour la classe NotMentioned** ni de F1 macro sur les trois classes.
- Le mot « labels » dans « macro average over labels » n'est pas défini plus précisément dans ce
  passage (hypothèses ou classes NLI) ; il n'est pas interprété ici.
- Pour Span NLI BERT, les auteurs font 10 essais d'hyperparamètres et rapportent « the average score
  of three models with the best development scores », critère de sélection : « macro average NLI
  accuracy » (p. 5). Les nombres en indice dans les tableaux sont l'écart-type sur ces trois modèles
  (p. 6 : « subscript numbers each of which denotes standard deviation of metrics over three runs »).
  Ci-dessous, l'indice est écrit entre parenthèses : « .885 (.025) » = .885 avec écart-type .025.

### Résultats principaux

**Source : Table 4, p. 6 (PDF ACL Anthology ; p. 1912 des actes ; même page dans le PDF arXiv v1)** — « Main results »

| Modèle | Evidence : mAP | Evidence : P@R80 | NLI : Acc. | NLI : F1 (C) | NLI : F1 (E) |
|---|---|---|---|---|---|
| Majority vote | — | — | .674 | .083 | .428 |
| Doc TF-IDF+SVM | — | — | .733 | .197 | .641 |
| Random | .024 | .000 | — | — | — |
| Span TF-IDF+Cosine | .381 | .057 | — | — | — |
| Span TF-IDF+SVM | .836 | .322 | — | — | — |
| SQuAD (BERTbase) | .825 (.004) | .574 (.004) | — | — | — |
| SQuAD (BERTlarge) | .869 (.005) | .661 (.043) | — | — | — |
| Ours (BERTbase) | .885 (.025) | .663 (.093) | .838 (.020) | .287 (.022) | .765 (.035) |
| Ours (BERTlarge) | .922 (.006) | .793 (.018) | .875 (.006) | .357 (.039) | .834 (.002) |

« Ours » = **Span NLI BERT**, le modèle proposé. Les baselines (§4.1, p. 5) : *Majority vote*
(« oracle majority label for each hypothesis », NLI seulement), *Doc TF-IDF+SVM* (NLI seulement),
*Span TF-IDF+Cosine* et *Span TF-IDF+SVM* (preuves seulement), *SQuAD BERT* (preuves seulement).

**Source : Table 3, p. 6 (PDF ACL Anthology ; p. 1912 des actes)** — « Results for different backbone
and pretrained models » (toutes les lignes sont des Span NLI BERT)

| Backbone Model | Fine-tuning Method | mAP | P@R80 | Acc. | F1 (C) | F1 (E) |
|---|---|---|---|---|---|---|
| BERTbase | None | .885 (.025) | .663 (.093) | .838 (.020) | .287 (.022) | .765 (.035) |
| BERTlarge | None | .922 (.006) | .793 (.018) | .875 (.006) | .357 (.039) | .834 (.002) |
| DeBERTa v2xlarge | None | .933 (.002) | .859 (.008) | .885 (.001) | .360 (.027) | .855 (.002) |
| BERTbase | Pretrained from scratch using a case law corpus (Zheng et al., 2021) | .870 (.015) | .578 (.052) | .831 (.032) | .289 (.026) | .783 (.040) |
| BERTbase | Fine-tuned on case law and contract corpora (Chalkidis et al., 2020) | .925 (.004) | .811 (.002) | .794 (.008) | .272 (.008) | .746 (.018) |
| DeBERTa v2xlarge | Fine-tuned on span identification (Hendrycks et al., 2021) | .936 (.002) | .860 (.003) | .892 (.001) | .405 (.016) | .859 (.005) |
| BERTbase | Fine-tuned on NDAs | .892 (.002) | .690 (.014) | .864 (.004) | .326 (.014) | .820 (.010) |
| BERTlarge | Fine-tuned on NDAs | .922 (.003) | .837 (.008) | .875 (.000) | .389 (.009) | .839 (.003) |

Texte p. 6 : DeBERTa v2 xlarge entraîné sur CUAD (Hendrycks et al., 2021) « gave marginal improvement on
NLI, making it the best performing model on the ContractNLI dataset ».

### Expériences contrôlées (chiffres complémentaires)

**Source : Table 5, p. 6 (PDF ACL Anthology)** — hypothèse remplacée par un jeton spécial (Symbol) ou donnée en texte (Text)

| Hypothesis Usage | mAP | P@R80 | Acc. | F1 (C) | F1 (E) |
|---|---|---|---|---|---|
| Symbol (BERTbase) | .857 (.044) | .574 (.136) | .830 (.014) | .294 (.075) | .751 (.027) |
| Symbol (BERTlarge) | .894 (.020) | .703 (.092) | .849 (.006) | .303 (.058) | .794 (.026) |
| Text (BERTbase) | .885 (.025) | .663 (.093) | .838 (.020) | .287 (.022) | .765 (.035) |
| Text (BERTlarge) | .922 (.006) | .793 (.018) | .875 (.016) | .357 (.039) | .834 (.002) |

Incohérence de l'article : la ligne « Text (BERTlarge) » devrait correspondre à « Ours (BERTlarge) » de
la Table 4, mais l'écart-type de l'accuracy est imprimé **.016** dans la Table 5 et **.006** dans les
Tables 3 et 4 (vérifié sur l'image de la page). Il est recopié tel quel.

**Source : Table 6, p. 7 (PDF ACL Anthology ; p. 1913 des actes)** — classification binaire
ENTAILMENT / CONTRADICTION avec les preuves réelles (« oracle evidence spans »)

| | Accuracy | F1 (C) | F1 (E) |
|---|---|---|---|
| Majority vote | .814 | .239 | .645 |
| Span NLI (BERTbase) | .883 (.006) | .490 (.007) | .795 (.005) |
| Span NLI (BERTlarge) | .899 (.004) | .492 (.065) | .820 (.012) |
| Oracle NLI (BERTbase) | .918 (.005) | .657 (.062) | .816 (.006) |
| Oracle NLI (BERTlarge) | .908 (.011) | .620 (.082) | .806 (.015) |

Attention : ces scores portent sur une tâche **à deux classes** (sans NotMentioned) ; ils ne sont pas
comparables aux colonnes NLI des Tables 3 et 4.

**Source : Table 7, p. 7 (PDF ACL Anthology)** — accuracy NLI avec ou sans « negation by exception »
(jeu de développement, meilleur Span NLI BERT BERTlarge, paires NotMentioned exclues, §5.2)

| Condition | Majority | Minority | Weighted | % minority label |
|---|---|---|---|---|
| w/o (local) | .91 | .77 | .84 | 21 |
| w/ (local) | .92 | .40 | .66 | 7 |
| w/o (non-local) | .98 | .72 | .85 | 19 |
| w/ (non-local) | .90 | .00 | .45 | 6 |

Fréquences données dans le texte (§5.2, p. 7) : négation par exception locale dans « 12% of
document-hypothesis pairs » (« 59% of documents ») ; non locale dans « 7% of document-hypothesis pairs
and 44% of documents ». Preuves discontinues : « 28% of document-hypothesis pairs » (« 81% of
documents »).

Autres tableaux non recopiés ici car hors du périmètre demandé : Table 8 (p. 7, preuves continues /
discontinues), Table 9 (p. 8, renvois aux définitions), Table 11 (p. 13, espace des hyperparamètres).

### Phrases de conclusion utiles (citations)

- §4.3, p. 6 : « Span NLI BERT performed significantly better than the baselines, both in terms of
  evidence identification and NLI. Nevertheless, the performance for contradiction labels is much
  worse than that of entailment labels, due to the imbalanced label distribution. »
- §4.3, p. 6 : « SQuAD BERT's mAP score was no better than that of Span TF-IDF+SVM ».
- §6, p. 8 : « the NLI part of our task is much more challenging than the evidence identification task ».

---

## Points non vérifiables ou à manier avec prudence

1. **CUAD, scores par catégorie** : uniquement en graphiques (Figures 4 et 8), sans valeurs
   imprimées ; non recopiés.
2. **CUAD, renvoi de figure** : le texte p. 7 cite « Figure 8 » pour les AUPR par catégorie, qui sont
   en réalité dans la Figure 4.
3. **ContractNLI, longueur moyenne** : 2,254.3 tokens dans la Table 2, « 2,254.0 » dans le texte (p. 3).
4. **ContractNLI, Table 5** : écart-type « .016 » au lieu de « .006 » pour l'accuracy de
   Text (BERTlarge).
5. **ContractNLI, Figure 2** : le jeu (train) n'est pas indiqué dans la légende ; la déduction
   « 423 documents = train » repose sur un calcul des sommes, pas sur une phrase de l'article.
6. **ContractNLI, F1 NotMentioned / F1 macro** : non publiés dans l'article.
7. **ContractNLI, nombre total de paires document-hypothèse** : non écrit dans l'article.

---

## Comparabilité avec les chiffres de ContractGuardian

Les chiffres des articles **ne se comparent pas directement** aux nôtres. Les différences portent sur la
tâche, l'unité mesurée et la façon de faire les moyennes :

| | Article | ContractGuardian | Conséquence |
|---|---|---|---|
| CUAD | 41 catégories ; une prédiction est juste si son recouvrement de Jaccard avec l'annotation est ≥ 0,5 ; AUPR sur des passages extraits | 3 familles regroupant 9 catégories ; classification de **segments** PDF (oui/non par famille) ; PR-AUC par segment (`02_matrices_confusion.csv`) | Ni la même tâche ni le même découpage (nos partitions ne sont pas les 80/20 de l'article) : PR-AUC et AUPR ne se comparent pas. |
| ContractNLI, NLI | Acc., F1 (C), F1 (E), moyennés d'abord par document puis par « labels » | Exactitude, F1 par classe (dont NotMentioned) et macro-F1 sur les trois classes, sur tous les couples (document, hypothèse) ; 16 hypothèses pour la famille confidentialité, 17 pour F4 | Les moyennes ne sont pas faites de la même façon. L'article ne publie ni le macro-F1 ni le F1 NotMentioned, donc ces chiffres n'ont pas d'équivalent. |
| ContractNLI, preuves | mAP et P@R80 | Précision, rappel et F1 des phrases citées au seuil 0,95 | Ce ne sont pas les mêmes métriques. |
| Découpage ContractNLI | 423 / 61 / 123 documents (Table 1) | Mêmes partitions officielles : dev 61 documents, test 123 documents (`evaluation_finale_test.json`) | Ici, les partitions sont bien les mêmes. |

Ces chiffres servent donc d'**ordre de grandeur et de contexte**. Dans le rapport, on peut écrire que
les articles rapportent, par exemple, une AUPR de 47.8 % pour DeBERTa-xlarge sur CUAD (Table 2), sans en
faire un classement face à nos résultats.
