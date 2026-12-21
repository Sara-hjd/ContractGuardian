# Matrices de confusion et PR-AUC (validation et dev)

**Statut** : calcul **descriptif fait après coup** (D-037), le 2026-12-21, avec les modèles et seuils
**figés** (D-031). Seuls la **validation CUAD** (61 contrats, 11 465 segments) et le **dev ContractNLI**
(61 documents) sont lus. Le test n'est pas ouvert, et aucun modèle, seuil ou fichier de résultats n'a changé.
**Script** : `evaluation/rapport_matrices.py`.
**Contrôle intégré** : la précision, le rappel et le F1 recalculés égalent, à 10⁻⁴ près, ceux déjà
enregistrés dans `data/processed/evaluation_finale_val.json` (évaluation finale de contrôle du 2026-11-30).
Le script s'arrête sinon. Le contrôle est passé pour les 4 familles et pour F4.
**Fichiers** : `02_matrices_confusion.csv`, `02_f4_confusion_dev.csv`, images locales `images/02_*.png`.

## F2 : une famille à la fois (segments, seuil figé)

VP = vrais positifs, FP = faux positifs, FN = faux négatifs, VN = vrais négatifs.

| Famille | Jeu | Seuil figé | Positifs | VP | FP | FN | VN | Précision | Rappel | F1 | **PR-AUC** | PR-AUC du hasard |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Durée | validation CUAD | 0,27 | 139 | 120 | 120 | 19 | 11 206 | 0,500 | 0,863 | 0,633 | **0,775** | 0,012 |
| Résiliation | validation CUAD | 0,54 | 94 | 49 | 49 | 45 | 11 322 | 0,500 | 0,521 | 0,510 | **0,555** | 0,008 |
| Responsabilité | validation CUAD | 0,34 | 101 | 77 | 76 | 24 | 11 288 | 0,503 | 0,762 | 0,606 | **0,707** | 0,009 |
| Confidentialité | dev ContractNLI | 0,95 | 527 | 460 | 80 | 67 | 2 265 | 0,852 | 0,873 | 0,862 | **0,913** | 0,184 |

Les modèles sont ceux du gel : Legal-BERT small (poids racine) pour la durée et la responsabilité, TF-IDF +
régression logistique pour la résiliation, Legal-BERT small pour la confidentialité.

**PR-AUC** : l'aire sous la courbe précision-rappel. On la calcule en faisant varier le seuil de 0 à 1, elle
ne dépend donc **pas** du seuil choisi. Elle vaut 1 pour un modèle parfait. Pour un modèle au hasard, elle
vaut à peu près la **part de positifs** (dernière colonne). C'est la bonne mesure quand les positifs sont
rares : ici 0,8 % à 1,2 % des segments CUAD.

## F4 : NLI, matrice 3 × 3 sur le dev (1 037 couples document-hypothèse)

| vrai \ prédit | NotMentioned | Entailment | Contradiction | total |
|---|---|---|---|---|
| **NotMentioned** | **285** | 121 | 17 | 423 |
| **Entailment** | 35 | **472** | 12 | 519 |
| **Contradiction** | 28 | 17 | **50** | 95 |

Macro-F1 recalculé : 0,7167, égal au chiffre enregistré (exactitude 0,778).

**Sur le test** : la matrice **n'est pas produite**. `evaluation/evaluation_finale.py` n'a enregistré que
les agrégats (exactitude, F1 par classe, macro-F1, preuves). Les prédictions couple par couple n'ont
**pas été sauvegardées**. Pour obtenir la matrice, il faudrait relancer le modèle sur le test, ce que
D-033 interdit (une seule exécution).

## Comment les lire

1. **Précision de 0,500 en durée et en résiliation** : ce n'est pas un hasard. Les seuils figés ont été
   choisis **sur cette même validation**, avec un critère de précision minimale (D-012). Ces chiffres sont
   donc **optimistes**. Les chiffres non biaisés sont ceux du test (README, `docs/analyses/test_final.md`).
2. **La PR-AUC est bien au-dessus du hasard** pour les quatre familles (0,555 à 0,913, contre 0,008 à
   0,184). La résiliation reste la famille la plus difficile, comme dans toutes les analyses précédentes.
3. **Durée** : à son seuil, le modèle retrouve 86 % des segments positifs, mais un segment signalé sur deux
   est faux (120 FP pour 120 VP). C'est le choix voulu d'un outil d'aide à la lecture : rater une clause
   coûte plus cher que relire un passage de trop.
4. **F4, l'erreur la plus fréquente** : 121 couples « non mentionné » sont classés « implique ». Le modèle
   affirme trop souvent qu'une hypothèse est couverte. **Contradiction** reste la classe la plus faible :
   50 sur 95, et 28 sont lues comme « non mentionné ». C'est cohérent avec son F1 (0,575 sur le dev,
   0,545 sur le test).
5. Ces chiffres sont **descriptifs** : ils ne servent à régler aucun modèle (règle 2).
