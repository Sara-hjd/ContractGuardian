"""Commande : mots de passe dans .env, premier administrateur, comptes de démonstration, contrats existants (D-036).

Aucun mot de passe n'est écrit dans le dépôt ni affiché : ils sont lus dans ``.env`` (jamais commité).
Depuis la racine du projet, avec le .venv et la base démarrée :

    PYTHONPATH=src .venv/bin/python -m cg.comptes.creer_comptes secrets      # remplit les mots de passe vides de .env
    PYTHONPATH=src .venv/bin/python -m cg.comptes.creer_comptes admin        # CG_ADMIN_NOM / CG_ADMIN_MOT_DE_PASSE
    PYTHONPATH=src .venv/bin/python -m cg.comptes.creer_comptes demo         # analyste.demo, relecteur.demo, admin.demo
    PYTHONPATH=src .venv/bin/python -m cg.comptes.creer_comptes attribuer analyste.demo   # contrats importés sans propriétaire
"""

import argparse
import os
import secrets
import sys
from pathlib import Path

import psycopg

from cg.comptes import depot
from cg.comptes.droits import ADMINISTRATEUR, ANALYSTE, RELECTEUR
from cg.stockage.connexion import RACINE, connecter, lire_configuration

FICHIER_ENV: Path = RACINE / ".env"
CLE_ADMIN_NOM, CLE_ADMIN_MDP = "CG_ADMIN_NOM", "CG_ADMIN_MOT_DE_PASSE"
DEMO: dict[str, tuple[str, str]] = {  # nom -> (rôle, clé du mot de passe dans .env)
    "analyste.demo": (ANALYSTE, "CG_DEMO_ANALYSTE_MOT_DE_PASSE"),
    "relecteur.demo": (RELECTEUR, "CG_DEMO_RELECTEUR_MOT_DE_PASSE"),
    "admin.demo": (ADMINISTRATEUR, "CG_DEMO_ADMIN_MOT_DE_PASSE"),
}
CLES_MOTS_DE_PASSE: tuple[str, ...] = (CLE_ADMIN_MDP, *(cle for _, cle in DEMO.values()))


def valeur(cle: str, chemin_env: Path = FICHIER_ENV) -> str:
    """Valeur d'une clé : variable d'environnement, sinon fichier ``.env`` ; chaîne vide si absente."""
    return os.environ.get(cle) or lire_configuration(chemin_env).get(cle, "")


def remplir_secrets(chemin_env: Path = FICHIER_ENV) -> list[str]:
    """Écrit un mot de passe aléatoire (24 caractères) pour chaque clé vide ou absente de ``.env``.

    Les valeurs déjà présentes ne sont jamais remplacées, et rien n'est affiché.

    Args:
        chemin_env: Fichier ``.env``.

    Returns:
        Les clés remplies.
    """
    lignes = chemin_env.read_text(encoding="utf-8").splitlines() if chemin_env.exists() else []
    presentes = {ligne.split("=", 1)[0].strip(): i for i, ligne in enumerate(lignes) if "=" in ligne and not ligne.lstrip().startswith("#")}
    remplies = []
    for cle in CLES_MOTS_DE_PASSE:
        if cle in presentes and lignes[presentes[cle]].split("=", 1)[1].strip():
            continue
        nouvelle = f"{cle}={secrets.token_urlsafe(18)}"
        if cle in presentes:
            lignes[presentes[cle]] = nouvelle
        else:
            lignes.append(nouvelle)
        remplies.append(cle)
    if remplies:
        chemin_env.write_text("\n".join(lignes) + "\n", encoding="utf-8")
        chemin_env.chmod(0o600)  # lisible par le seul propriétaire du fichier
    return remplies


def creer_si_absent(connexion: psycopg.Connection, nom: str, role: str, cle_mdp: str, reinitialiser: bool) -> str:
    """Crée un compte avec le mot de passe lu dans ``.env`` (ou le réinitialise si demandé).

    Args:
        connexion: Connexion à la base.
        nom: Nom du compte.
        role: Rôle du compte.
        cle_mdp: Clé du mot de passe dans ``.env``.
        reinitialiser: Si le compte existe, remet le mot de passe de ``.env`` (et révoque ses sessions).

    Returns:
        Un compte rendu d'une ligne (sans mot de passe).

    Raises:
        SystemExit: Si la clé est vide dans ``.env``.
    """
    mot_de_passe = valeur(cle_mdp)
    if not mot_de_passe:
        sys.exit(f"{cle_mdp} est vide dans .env : lancer d'abord la sous-commande « secrets ».")
    existant = depot.compte_par_nom(connexion, nom)
    if existant is None:
        depot.creer_utilisateur(connexion, nom, role, mot_de_passe)
        return f"créé : {nom} ({role})"
    if reinitialiser:
        depot.modifier_compte(connexion, existant["id"], mot_de_passe=mot_de_passe, actif=True)
        return f"mot de passe réinitialisé : {nom} ({existant['role']})"
    return f"existe déjà : {nom} ({existant['role']})"


def attribuer_contrats(connexion: psycopg.Connection, nom: str) -> int:
    """Donne à un compte les contrats importés qui n'ont pas encore de propriétaire.

    Args:
        connexion: Connexion à la base.
        nom: Compte analyste ou relecteur qui devient propriétaire.

    Returns:
        Le nombre de contrats attribués.

    Raises:
        SystemExit: Si le compte n'existe pas ou n'a pas un rôle qui lit des contrats.
    """
    trouve = depot.compte_par_nom(connexion, nom)
    if trouve is None or trouve["role"] not in (ANALYSTE, RELECTEUR):
        sys.exit(f"Compte analyste ou relecteur introuvable : {nom}")
    with connexion.cursor() as c:
        c.execute("UPDATE contrats SET proprietaire_id = %s WHERE source = 'import' AND proprietaire_id IS NULL",
                  (trouve["id"],))
        return c.rowcount


def main() -> None:
    """Point d'entrée de la commande."""
    parseur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sous = parseur.add_subparsers(dest="action", required=True)
    sous.add_parser("secrets", help="remplir les mots de passe vides de .env (sans les afficher)")
    for nom in ("admin", "demo"):
        p = sous.add_parser(nom, help=f"créer les comptes « {nom} » à partir de .env")
        p.add_argument("--reinitialiser", action="store_true", help="remettre le mot de passe de .env si le compte existe")
    p = sous.add_parser("attribuer", help="attribuer les contrats importés sans propriétaire")
    p.add_argument("nom", help="compte propriétaire (par exemple analyste.demo)")
    args = parseur.parse_args()

    if args.action == "secrets":
        remplies = remplir_secrets()
        print(f"clés remplies dans .env : {', '.join(remplies) if remplies else 'aucune (déjà présentes)'}")
        return
    with connecter() as connexion:
        if args.action == "admin":
            nom = valeur(CLE_ADMIN_NOM)
            if not nom:
                sys.exit(f"{CLE_ADMIN_NOM} est vide dans .env.")
            print(creer_si_absent(connexion, nom, ADMINISTRATEUR, CLE_ADMIN_MDP, args.reinitialiser))
        elif args.action == "demo":
            for nom, (role, cle) in DEMO.items():
                print(creer_si_absent(connexion, nom, role, cle, args.reinitialiser))
        else:
            print(f"contrats attribués à {args.nom} : {attribuer_contrats(connexion, args.nom)}")


if __name__ == "__main__":
    main()
