"""Contrôle d'accès de l'API (D-036) : session courante, rôle exigé, origine des requêtes.

Place dans le projet : **chaque** route de l'API (sauf ``/sante`` et ``/auth/connexion``) déclare la
dépendance ``exiger(...)`` ; un test parcourt toutes les routes pour le vérifier. L'interface masque des
boutons, mais c'est ici que les droits sont réellement appliqués.

- 401 : pas de session, session inconnue, expirée (30 min d'inactivité ou 8 h) ou compte désactivé ;
- 403 : session valide mais rôle insuffisant, ou requête venue d'une autre origine.
"""

import os
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import datetime, timezone

import psycopg
from fastapi import Depends, HTTPException, Request

from cg.comptes import depot
from cg.comptes.sessions import NOM_COOKIE, RAFRAICHIR_ACTIVITE, est_valide
from cg.stockage.connexion import connecter

# Origines autorisées pour les requêtes qui modifient (POST, PATCH…) : l'interface de développement.
ORIGINES: frozenset[str] = frozenset(os.environ.get(
    "CG_ORIGINES", "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174").split(","))
COOKIE_SECURISE: bool = os.environ.get("CG_COOKIE_SECURE", "0") == "1"  # « 1 » derrière HTTPS


@dataclass(frozen=True)
class Utilisateur:
    """Compte authentifié de la requête.

    Attributes:
        id: Identifiant du compte.
        nom: Nom d'utilisateur.
        role: ``analyste``, ``relecteur`` ou ``administrateur``.
        jeton: Jeton de la session (pour la déconnexion).
    """

    id: int
    nom: str
    role: str
    jeton: str = ""


def maintenant() -> datetime:
    """Heure courante avec fuseau (remplaçable dans les tests)."""
    return datetime.now(timezone.utc)


def connexion() -> Iterator[psycopg.Connection]:
    """Une connexion à la base par requête."""
    with connecter() as c:
        yield c


def verifier_origine(request: Request) -> None:
    """Refuse une requête qui modifie et vient d'une autre origine (falsification de requête).

    Les clients sans en-tête ``Origin`` (tests, curl) sont acceptés : seul un navigateur l'envoie,
    et c'est lui qu'un site tiers pourrait détourner.

    Raises:
        HTTPException: 403 si l'origine n'est pas autorisée.
    """
    origine = request.headers.get("origin")
    if request.method not in ("GET", "HEAD", "OPTIONS") and origine and origine not in ORIGINES:
        raise HTTPException(status_code=403, detail="Origine de la requête non autorisée.")


def session_courante(request: Request, c: psycopg.Connection = Depends(connexion)) -> Utilisateur:
    """Compte de la session envoyée dans le cookie.

    Raises:
        HTTPException: 401 si la session est absente, inconnue, expirée ou si le compte est désactivé.
    """
    verifier_origine(request)
    jeton = request.cookies.get(NOM_COOKIE)
    trouve = depot.lire_session(c, jeton) if jeton else None
    t = maintenant()
    if trouve is None or not est_valide(trouve[0], t) or not trouve[1]["actif"]:
        raise HTTPException(status_code=401, detail="Session absente ou expirée : reconnectez-vous.")
    etat, compte = trouve
    if t - etat.derniere_activite >= RAFRAICHIR_ACTIVITE:
        depot.noter_activite(c, jeton, compte["id"], t)
    return Utilisateur(compte["id"], compte["nom"], compte["role"], jeton)


class Exige:
    """Dépendance « rôle exigé » ; sa présence sur chaque route est vérifiée par un test.

    Args:
        roles: Rôles autorisés.
    """

    def __init__(self, *roles: str) -> None:
        self.roles = frozenset(roles)

    def __call__(self, utilisateur: Utilisateur = Depends(session_courante)) -> Utilisateur:
        """Renvoie le compte s'il a l'un des rôles autorisés.

        Raises:
            HTTPException: 403 sinon.
        """
        if utilisateur.role not in self.roles:
            raise HTTPException(status_code=403, detail="Action non autorisée pour votre rôle.")
        return utilisateur


def exiger(*roles: str) -> Callable[..., Utilisateur]:
    """Raccourci : ``Depends(exiger("analyste", "relecteur"))``."""
    return Exige(*roles)
