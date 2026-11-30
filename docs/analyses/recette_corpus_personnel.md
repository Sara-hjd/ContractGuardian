# Recette sur le corpus personnel (critère n° 1 et comparaison V1/V2) — 2026-11-30

*Contrats publics EDGAR jamais vus par les modèles (D-034), importés par l'application (PDF générés à partir du
HTML d'EDGAR). Modèles figés (D-031). Aucun réglage. Références seulement : aucun texte de contrat ici.*

## Critère de recette n° 1 : « au moins 3 catégories retrouvées et surlignées dans un contrat inédit »

| Contrat (D-034) | Id | Pages | Segments | Clauses détectées par famille | Non traçables | Verdict |
|---|---|---|---|---|---|---|
| n° 1 Krispy Kreme / BakeMark (distribution) | 513 | 12 | 92 | confidentialité 8, durée 3, résiliation 2, responsabilité 3 | 0 | **4 familles** ; surlignage correct mais peu lisible (gros blocs où les couleurs se superposent) ; la meilleure clause « résiliation » est une **erreur** (passage sur l'audit des prix) |
| n° 4 QT Imaging / NXC, V1 (distribution) | 514 | 10 | 152 | responsabilité 7, confidentialité 4, durée 3, résiliation 2 | 0 | **Critère atteint** : page 8, confidentialité (art. 17), durée (18 a) et résiliation (18 b) surlignées distinctement ; responsabilité en page 7 (art. 14) ; sections bien repérées |
| n° 5 QT Imaging / NXC, V2 | 515 | 12 | 183 | durée 13, confidentialité 5, responsabilité 5, résiliation 3 | 0 | 4 familles (les 13 « durée » comptent un tableau de mois en annexe) |

## Comparaison V1/V2 (n° 4 → n° 5, `GET /comparaisons?v1=514&v2=515`, trace n° 6)

- **Changements réels bien repérés** : fin du contrat **31 décembre 2025 → 31 décembre 2026** (durée, similarité
  0,997) ; date d'effet 10 juin → 11 décembre 2024 (durée) ; **ajout** d'une obligation d'assistance technique
  après la fin (résiliation) ; reformulations en confidentialité et responsabilité.
- **Bruit** : 163 changements au total, dont 138 hors des 4 familles ; beaucoup viennent de segments **découpés
  autrement** (pagination différente) ou d'une annexe ajoutée (tableau de mois). C'est la limite écrite dans
  D-032 : le seuil de similarité (0,6) n'est pas évalué ; la lecture doit partir du **résumé par famille**.

## À dire à l'encadrant
Sur des contrats récents jamais vus, l'outil retrouve les 4 familles et les surligne ; la qualité du surlignage
dépend de la mise en page du PDF (ici générée à partir du HTML). La comparaison V1/V2 trouve les vrais
changements de durée, mais avec beaucoup de bruit : c'est une aide à la relecture, pas un résumé fiable.
