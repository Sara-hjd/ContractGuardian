# Guide de rédaction — variantes pour le test de robustesse de F5 (cahier PFA-13)

*Pour : Sara et Ilyas. Version 1, 2027-01-01.*

## But

Le cahier PFA-13 (section 05) demande un **test de robustesse rédactionnelle** : le système trouve-t-il
toujours le bon passage, et s'abstient-il de la même façon, quand on **pose la même question autrement** ?

On prend **30 questions de validation avec réponse**, une par catégorie CUAD, tirées avec la graine 0 par
`evaluation/robustesse_preparer.py`. Chacune est réécrite en **deux variantes de même sens**. Le script
`evaluation/rapport_robustesse.py` compare ensuite, sur les originales et les variantes :
- le **Recall@5** de la recherche hybride ;
- le **taux d'abstention** du RAG.

C'est une mesure **descriptive** (D-037) : les modèles et les seuils sont figés, et rien n'est réglé avec ces
résultats.

## Ce qu'il faut produire

Pour chaque ligne de `data/annotations/f5_robustesse/variantes_v1.csv` (R01 à R30), lire la question
d'origine dans `data/processed/robustesse_originales.csv` (fichier local, **jamais commité**), puis écrire :

| Colonne | Consigne | Exemple (catégorie *Cap On Liability*) |
|---|---|---|
| `variante_synonymes` | Remplacer les mots importants par des **synonymes** ou des équivalents courants, **sans changer l'ordre** général de la phrase. | Originale : « Does the contract include a cap on liability upon the breach of a party's obligation? » → « Does the agreement contain a limit on liability if a party breaches its obligations? » |
| `variante_ordre` | Garder **les mêmes mots** autant que possible, mais **changer l'ordre** ou la construction (question directe ou indirecte, actif ou passif, complément déplacé). | « Upon the breach of a party's obligation, is liability capped under the contract? » |
| `auteur` | votre identifiant GitHub | `Sara-hjd` |
| `date` | AAAA-MM-JJ | `2027-01-02` |

L'exemple est **inventé** pour illustrer la consigne : il ne vient pas du fichier.

## Règles

1. **Même sens, même réponse** : la variante doit attendre **exactement** le même passage du contrat.
   N'ajoutez aucune précision, ne retirez aucune condition.
2. **En anglais, avec vos mots**, 300 caractères au plus. Ne recopiez jamais une phrase du contrat.
3. **Pas de simplification** : si l'originale est longue (une catégorie suivie de sa description CUAD),
   gardez tout son contenu.
4. **Une variante = un seul type de changement** : synonymes dans la première, ordre des mots dans la seconde.
   Cela permet de savoir lequel gêne le système.
5. **Répartition** : chaque ligne a un seul auteur, par exemple R01 à R15 pour Sara et R16 à R30 pour Ilyas.
   L'autre membre relit ensuite toutes les variantes pour vérifier que le sens est conservé.
6. Ne modifiez **pas** `id_question`, `titre` ni `categorie`.

## Contrôles

```bash
.venv/bin/python -m pytest tests/test_annotations.py        # colonnes et longueurs
PYTHONPATH=src:evaluation .venv/bin/python -u evaluation/rapport_robustesse.py   # après les 60 variantes
```

Le script de mesure refuse de démarrer tant qu'une variante manque, qu'une question n'est pas de
validation ou qu'un modèle n'est pas conforme au gel.
