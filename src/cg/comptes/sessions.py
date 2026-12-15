"""Règles des sessions : jeton, expiration, « connecté » (D-036).

Place dans le projet : après la connexion, le navigateur reçoit un **jeton aléatoire** dans un cookie HttpOnly
(le JavaScript ne peut pas le lire) ; il le renvoie à chaque requête. La base ne garde que l'**empreinte**
SHA-256 du jeton : une copie de la base ne permet pas d'usurper une session. Ce module ne touche pas la base ;
il dit seulement si une session est encore valide.
"""

import hashlib
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta

INACTIVITE_MAX: timedelta = timedelta(minutes=30)
DUREE_MAX: timedelta = timedelta(hours=8)
FENETRE_CONNECTE: timedelta = timedelta(minutes=15)   # « connecté » = activité depuis moins de 15 min
RAFRAICHIR_ACTIVITE: timedelta = timedelta(seconds=60)  # évite une écriture en base à chaque requête
NOM_COOKIE: str = "cg_session"


@dataclass(frozen=True)
class EtatSession:
    """Ce que la base sait d'une session.

    Attributes:
        cree_le: Ouverture de la session.
        expire_le: Fin absolue (ouverture + 8 h).
        derniere_activite: Dernière requête reçue.
        revoquee_le: Date de déconnexion ou de révocation, sinon ``None``.
    """

    cree_le: datetime
    expire_le: datetime
    derniere_activite: datetime
    revoquee_le: datetime | None


def nouveau_jeton() -> tuple[str, str]:
    """Tire un jeton de 256 bits et calcule son empreinte.

    Returns:
        ``(jeton, empreinte)`` : le jeton va dans le cookie, l'empreinte dans la base.
    """
    jeton = secrets.token_urlsafe(32)
    return jeton, empreinte_jeton(jeton)


def empreinte_jeton(jeton: str) -> str:
    """Empreinte SHA-256 (hexadécimale) d'un jeton de session.

    Args:
        jeton: Valeur du cookie.

    Returns:
        L'empreinte enregistrée en base.
    """
    return hashlib.sha256(jeton.encode("utf-8")).hexdigest()


def est_valide(etat: EtatSession, maintenant: datetime) -> bool:
    """Une session est valide si elle n'est ni révoquée, ni expirée, ni inactive depuis trop longtemps.

    Args:
        etat: Dates de la session.
        maintenant: Heure de la requête (avec fuseau).

    Returns:
        Vrai si la requête peut être acceptée.
    """
    return (etat.revoquee_le is None and maintenant < etat.expire_le
            and maintenant - etat.derniere_activite < INACTIVITE_MAX)
