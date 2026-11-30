# `cg.corpus_personnel` — contrats publics inédits pour la démonstration (D-034)

10 contrats EDGAR déposés à partir de 2022, absents de CUAD : démonstration et critère de recette 1.
**Jamais utilisés pour régler quoi que ce soit.** Texte jamais commité (`data/raw/corpus_personnel/`).

| Fichier | Rôle |
|---|---|
| `sources.py` | Les 10 contrats validés par Sara (références seulement : titre, sociétés, dépôt, lien EDGAR). |
| `telecharger.py` | Téléchargement poli sur EDGAR (contact lu dans `.env`, variable `EDGAR_CONTACT` ; une requête toutes les 3 s), empreintes SHA-256, **PDF générés localement à partir du HTML** (texte par paragraphes, PyMuPDF), manifeste. |

```bash
PYTHONPATH=src .venv/bin/python -m cg.corpus_personnel.telecharger                  # téléchargement + PDF
PYTHONPATH=src .venv/bin/python -m cg.corpus_personnel.telecharger --regenerer-pdf   # PDF seulement
```
Les PDF s'importent ensuite dans l'application (« Importer un contrat PDF »).
