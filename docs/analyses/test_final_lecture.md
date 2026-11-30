# Lecture des résultats du test final (D-033) — validation contre test

*Rapport brut, publié tel quel : `docs/analyses/test_final.md` (exécution unique, 2026-11-30, 03:30 → 03:52 UTC,
après la signature de D-033 commitée à 03:29 UTC, commit `008723f`). Aucun réglage, aucune relance.*

| Fonctionnalité | Mesure | Validation | **Test** (IC95) | Lecture |
|---|---|---|---|---|
| F2 retenu (macro, 3 familles) | Rappel par annotation | 0,809 | **0,794** | Stable : l'outil retrouve ~8 clauses sur 10 |
| F2 durée | Rappel par annotation · précision | 0,909 · 0,500 | **0,927 · 0,404** | Rappel stable, précision en baisse |
| F2 résiliation | Rappel par annotation · précision | 0,640 · 0,500 | **0,582 · 0,341** | Famille la plus faible |
| F2 responsabilité | Rappel par annotation · précision | 0,879 · 0,503 | **0,873 · 0,443** | Rappel stable, précision en baisse |
| F2 retenu (macro) | F1 par segment | 0,583 | **0,511** | Baisse due à la précision |
| F2 baselines (macro, test) | Rappel par annotation | TF-IDF 0,794 ; BM25 0,396 ; mots-clés 0,699 | **TF-IDF 0,774 ; BM25 0,352 ; mots-clés 0,696** (précision 0,13) | Même ordre que sur la validation : retenu ≥ TF-IDF ≫ mots-clés, BM25 |
| F2 confidentialité | F1 · rappel par évidence | 0,862 · 0,920 | **0,839 (IC 0,811–0,863) · 0,887** | Légère baisse, dans la marge |
| F4 NLI | Macro-F1 · F1 des évidences | 0,717 · 0,630 | **0,716 (0,693–0,738) · 0,627** | Identique |
| Calibration | ECE (NLI document) | 0,050 | **0,037** | La certitude affichée reste honnête |
| F5 recherche | Rappel@5 · MRR (hybride BM25) | 0,602 · 0,469 | **0,618 · 0,486** | Stable ; hybride BM25 toujours la meilleure méthode |
| F5 RAG + NLI 0,85 | Exactitude équilibrée | 0,560 (0,503–0,624) | **0,607 (0,545–0,673)** | Un peu mieux, intervalles qui se recouvrent |
| F5 RAG + NLI 0,85 | Réponses fausses / données | 0,575 | **0,553** | Plus d'une réponse sur deux reste à vérifier |
| F5 extractif | Exactitude équilibrée | 0,480 | **0,505** | Le RAG reste nettement meilleur |
| F5 fidélité automatique | Éléments critiques retrouvés | 1,000 (7 réponses) | **0,957** | Rares chiffres absents du passage cité |

## Ce qu'il faut retenir
1. **Les résultats tiennent sur des contrats jamais vus** : F4, la recherche, le RAG et le rappel des clauses de F2
   sont stables (écarts dans les intervalles de confiance).
2. **La précision de F2 baisse (0,50 → 0,34 à 0,44)**. C'est attendu : les seuils ont été choisis sur la validation
   comme les **plus bas** atteignant 0,50 de précision (D-012) ; le test, indépendant, donne une estimation plus
   honnête. Concrètement, environ 6 détections sur 10 sont à écarter à la relecture, d'où le bouton « à vérifier ».
3. **La résiliation est la famille la plus faible** (58 % des clauses retrouvées, précision 0,34) : peu
   d'exemples d'entraînement (D-012) et des formulations très variées.
4. **Le RAG s'abstient bien (87 % de bonnes abstentions)** mais, quand il répond, il cite un segment non annoté
   par CUAD dans 55 % des cas : ses réponses restent des **pistes à vérifier**, comme l'affiche l'interface.
5. **Le choix des modèles est confirmé** : le modèle retenu par famille dépasse TF-IDF (0,794 contre 0,774) et
   les baselines mots-clés et BM25 restent loin derrière, comme sur la validation.
