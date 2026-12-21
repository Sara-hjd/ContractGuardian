# Captures supplémentaires de l'application

**Statut** : captures prises le 2026-12-21 avec Playwright (navigateur Microsoft Edge, fenêtre de
1440 × 900) et les comptes de démonstration. Les images restent **en local**, dans `docs/rapport/images/`,
qui est ignoré par Git : elles montrent du texte de contrats.
**Script** : `frontend/e2e/captures_rapport.mjs`. Il est séparé de `e2e/captures.mjs`, qui n'a pas été modifié.
**Contrats** : *QT Imaging — NXC · Distribution*, versions V1 et V2, du **corpus personnel** (D-034, contrats
publics EDGAR hors CUAD), qui appartiennent au compte `analyste`. Aucun contrat de test n'est utilisé.
**Liste des documents à gauche** : masquée par une feuille de style ajoutée pendant la capture (la barre
latérale est cachée, la zone principale prend toute la largeur). L'application n'est pas modifiée.

| Image (locale) | Compte | Ce qu'elle montre |
|---|---|---|
| `images/05_export_boutons.png` | analyste | L'onglet Synthèse et le bloc « Exporter le rapport » (boutons PDF et JSON) |
| `images/05_export_json.png` | analyste | Le début du rapport JSON exporté (4 000 premiers caractères, mis en forme) |
| `images/05_export_pdf_p1.png`, `05_export_pdf_p2.png` | analyste | Les pages 1 et 2 du rapport PDF exporté (5 pages) : avertissement, limites, clauses détectées avec page, positions, section, score, certitude et statut de revue |
| `images/05_comparer_v1_v2.png` | analyste | La comparaison V1/V2 : résumé par famille (modifiés, ajoutés, supprimés), passages côte à côte avec les mots changés surlignés, trace |
| `images/05_hypothese_nli.png` | analyste | L'onglet Hypothèse (NLI) : « Some obligations of Agreement may survive termination of Agreement. » → « Le contrat implique l'hypothèse », certitude estimée, phrases qui appuient la décision avec leur page |
| `images/05_utilisateurs.png` | admin.demo | La gestion des utilisateurs : comptes, rôles, état, dates, création d'un compte (aucun mot de passe affiché) |

**Le PDF exporté** est enregistré hors du dépôt (dossier temporaire), puis converti en images avec PyMuPDF.

**Effet de bord** : les captures passent par l'application. Elles ont donc créé des traces normales
dans l'historique de l'analyste : 2 exports, 1 comparaison, 1 NLI et 8 calculs d'alertes (traces
n° 299 à 310), sur les contrats 514 et 641.

## Relancer

Il faut l'API sur le port 8000 et l'interface sur `CG_URL` (par défaut http://localhost:5174) :

```bash
cd frontend
CG_PDF_EXPORT=/chemin/hors/du/depot/export.pdf node e2e/captures_rapport.mjs
```
