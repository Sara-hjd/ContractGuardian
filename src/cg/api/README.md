# `src/cg/api/` — API FastAPI (F6)

Rôle : façade HTTP de l'application, utilisée par l'interface React (`frontend/`). Toute la logique
est dans `services.py`, qui réutilise F1 à F5. **Chaque réponse contient un `avertissement`** (pas
d'avis juridique) et **chaque citation porte sa page et ses positions** (règle 1).

| Route | Rôle | Fonctionnalité |
|---|---|---|
| `GET /sante` | Base joignable, modèle de langage configuré | — |
| `GET /contrats` | Contrats importés | — |
| `POST /contrats` | Importer un PDF : extraction par blocs, segments, vecteurs, clauses, traçabilité vérifiée en SQL | F1, F2, F5, F7 |
| `GET /contrats/{id}/clauses` | Clauses détectées, avec citation exacte | F2 (D-012, D-013) |
| `POST /contrats/{id}/questions` | `{"question", "mode": "rag" \| "extractif"}` : réponse citée ou abstention | F5 (D-015 à D-017) |
| `GET /contrats/{id}/alertes` | Points à vérifier entre clauses — **expérimental** | F3 (D-018) |
| `POST /contrats/{id}/nli` | `{"hypothese"}` : implique / contredit / non mentionné + évidences | F4 (D-014) |

## Comptes et droits (D-036)

`securite.py` : chaque route déclare `exiger(rôles…)` (test : `tests/test_api_droits.py` parcourt toutes les
routes) ; seules `GET /sante` et `POST /auth/connexion` sont publiques. Session dans un cookie HttpOnly
`cg_session` (SameSite=Strict) ; 401 = pas de session ou session expirée, 403 = rôle insuffisant ou origine
étrangère, 404 = contrat d'un autre compte (on ne révèle pas son existence).

| Route | Rôles |
|---|---|
| `POST /auth/connexion`, `POST /auth/deconnexion`, `GET /auth/moi`, `POST /auth/mot-de-passe` | tous (connexion : public) |
| `/contrats…`, `/comparaisons`, `/executions/{id}`, `/explications` | analyste (ses contrats), relecteur (équipe) |
| `POST /contrats/{id}/revues` | analyste : `a_verifier` ; relecteur : les trois statuts ; chaque changement tracé |
| `GET /contrats/{id}/revues/historique` | analyste, relecteur : qui, quand, ancien et nouveau statut |
| `/admin/…` | administrateur seulement (tableau de bord, comptes, traces sans contenu) |

Tableau de bord (`admin.py`, données dans `tableau_de_bord.py` et `fiches_fonctionnalites.py`, **lecture seule**) :
`GET /admin/fonctionnalites` (D-037 : une fiche par fonctionnalité F1 à F7 selon le référentiel d'évaluation de
l'encadrant — métriques et pourquoi, résultats lus, essais d'entraînement, conformité ; latence p50 / p95 calculée
après coup, descriptive), `GET /admin/qualite`
(résultats enregistrés de validation et de test, méthodes, calibration, courbes MLflow), `GET /admin/gel`
(registre D-031, empreintes vérifiées en direct), `GET /admin/utilisation` (indicateurs d'usage, non
scientifiques), `GET /admin/traces` (métadonnées), `GET /admin/sante` (base, API, Ollama),
`GET|POST /admin/utilisateurs`, `PATCH /admin/utilisateurs/{id}`, `POST /admin/utilisateurs/{id}/mot-de-passe`.

## Lancer

```bash
open -a Docker && docker compose up -d                       # base
open -a Ollama                                               # LLM local (D-016)
PYTHONPATH=src .venv/bin/python -m uvicorn cg.api.app:app --port 8000
# documentation interactive : http://127.0.0.1:8000/docs
```

Les modèles entraînés doivent être dans `models/` (voir le README principal, « Installation »).
