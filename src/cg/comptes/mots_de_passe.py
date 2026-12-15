"""Hachage et vérification des mots de passe avec argon2id (D-036).

Place dans le projet : la base ne garde jamais un mot de passe, seulement son **empreinte** argon2id.
À la connexion, on vérifie le mot de passe tapé contre cette empreinte. argon2id est volontairement lent
et gourmand en mémoire : essayer des milliards de mots de passe sur une base volée devient très coûteux.
"""

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

LONGUEUR_MINIMALE: int = 10  # D-036, amendée par Sara le 2026-12-15 (12 auparavant)
# Paramètres par défaut d'argon2-cffi (profil recommandé par la RFC 9106) : argon2id, 64 Mio, 3 passes.
_HACHEUR = PasswordHasher()
# Empreinte d'un mot de passe jetable : vérifiée quand le nom est inconnu, pour que la réponse prenne
# le même temps qu'il existe ou non (on ne révèle pas quels noms existent).
_EMPREINTE_LEURRE: str = _HACHEUR.hash("compte-inexistant-leurre")


def valider(mot_de_passe: str) -> None:
    """Vérifie qu'un nouveau mot de passe respecte la règle de longueur.

    Args:
        mot_de_passe: Mot de passe proposé.

    Raises:
        ValueError: S'il fait moins de ``LONGUEUR_MINIMALE`` caractères.
    """
    if len(mot_de_passe) < LONGUEUR_MINIMALE:
        raise ValueError(f"Le mot de passe doit contenir au moins {LONGUEUR_MINIMALE} caractères.")


def hacher(mot_de_passe: str) -> str:
    """Calcule l'empreinte argon2id d'un mot de passe (sel aléatoire inclus dans l'empreinte).

    Args:
        mot_de_passe: Mot de passe en clair (jamais enregistré).

    Returns:
        L'empreinte au format standard ``$argon2id$v=19$m=…``.

    Raises:
        ValueError: Si le mot de passe est trop court.
    """
    valider(mot_de_passe)
    return _HACHEUR.hash(mot_de_passe)


def verifier(empreinte: str | None, mot_de_passe: str) -> bool:
    """Vérifie un mot de passe contre son empreinte.

    Args:
        empreinte: Empreinte enregistrée ; ``None`` si le compte n'existe pas (comparaison à un leurre).
        mot_de_passe: Mot de passe tapé.

    Returns:
        Vrai seulement si l'empreinte existe et correspond.
    """
    try:
        ok = _HACHEUR.verify(empreinte or _EMPREINTE_LEURRE, mot_de_passe)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False
    return ok and empreinte is not None
