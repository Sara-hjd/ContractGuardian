# `src/cg/comptes/` — comptes, sessions et droits (D-036)

Rôle : savoir **qui** utilise l'application et **ce qu'il a le droit de faire**. Trois rôles :
analyste (ses contrats), relecteur (contrats de l'équipe, valide ou rejette), administrateur
(tableau de bord, comptes, traces ; jamais le contenu des contrats). L'API vérifie ces droits sur
chaque route ; l'interface ne fait que masquer ce que l'API refuserait.

| Fichier | Contenu |
|---|---|
| `droits.py` | Rôles et règles : qui lit quel contrat, qui donne quel statut de revue. |
| `mots_de_passe.py` | Empreinte argon2id ; 10 caractères minimum ; vérification à durée constante. |
| `sessions.py` | Jeton aléatoire (cookie HttpOnly), empreinte SHA-256 en base ; expiration : 30 min d'inactivité, 8 h au plus. |
| `authentification.py` | Connexion : 5 échecs en 15 min → blocage (sauf administrateur, amendement de D-036) ; message identique quel que soit le motif. |
| `depot.py` | Requêtes SQL : comptes, sessions, tentatives de connexion. |
| `creer_comptes.py` | Commande : mots de passe dans `.env`, premier administrateur, comptes de démonstration, contrats existants. |

Tables : `db/init/006_comptes.sql` (`utilisateurs`, `sessions`, `tentatives_connexion`, `decisions_revue`,
colonnes `contrats.proprietaire_id`, `executions.utilisateur_id`, `revues.maj_par`).

## Mise en place sur une base existante

```bash
docker exec -i cg-postgres psql -U cg -d contractguardian < db/init/006_comptes.sql
PYTHONPATH=src .venv/bin/python -m cg.comptes.creer_comptes secrets     # mots de passe aléatoires dans .env
PYTHONPATH=src .venv/bin/python -m cg.comptes.creer_comptes admin       # premier administrateur (CG_ADMIN_NOM)
PYTHONPATH=src .venv/bin/python -m cg.comptes.creer_comptes demo        # un compte de démonstration par rôle
PYTHONPATH=src .venv/bin/python -m cg.comptes.creer_comptes attribuer analyste
```

Aucun mot de passe n'est dans le dépôt : ils sont dans `.env` (jamais commité), et jamais affichés.
