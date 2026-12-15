"""Accès à la base pour les comptes, les sessions et les tentatives de connexion (D-036).

Place dans le projet : toutes les requêtes SQL des comptes sont ici ; l'API et la commande
``creer_comptes`` passent par ces fonctions. Les heures sont fournies par l'appelant (``maintenant``),
pour que les tests puissent simuler une session expirée sans attendre.
"""

from datetime import datetime

import psycopg

from cg.comptes import mots_de_passe
from cg.comptes.droits import ADMINISTRATEUR, ROLES
from cg.comptes.sessions import DUREE_MAX, FENETRE_CONNECTE, EtatSession, empreinte_jeton, nouveau_jeton

_CHAMPS = ("id", "nom", "role", "actif", "cree_le", "derniere_connexion", "derniere_activite")


def _iso(valeur: datetime | None) -> str | None:
    return valeur.isoformat() if valeur else None


def creer_utilisateur(connexion: psycopg.Connection, nom: str, role: str, mot_de_passe: str) -> int:
    """Crée un compte actif.

    Args:
        connexion: Connexion à la base.
        nom: Nom d'utilisateur (3 à 40 caractères : minuscules, chiffres, « . », « _ », « - »).
        role: ``analyste``, ``relecteur`` ou ``administrateur``.
        mot_de_passe: Mot de passe en clair (seule son empreinte est enregistrée).

    Returns:
        L'identifiant du compte.

    Raises:
        ValueError: Rôle inconnu ou mot de passe trop court.
        psycopg.errors.UniqueViolation: Si le nom existe déjà.
        psycopg.errors.CheckViolation: Si le nom ne respecte pas le format.
    """
    if role not in ROLES:
        raise ValueError(f"Rôle inconnu : {role}")
    empreinte = mots_de_passe.hacher(mot_de_passe)
    with connexion.cursor() as c:
        c.execute("INSERT INTO utilisateurs (nom, role, mot_de_passe) VALUES (%s, %s, %s) RETURNING id",
                  (nom, role, empreinte))
        return c.fetchone()[0]


def compte_par_nom(connexion: psycopg.Connection, nom: str) -> dict | None:
    """Compte complet (empreinte du mot de passe comprise), pour la connexion.

    Args:
        connexion: Connexion à la base.
        nom: Nom d'utilisateur.

    Returns:
        ``{id, nom, role, actif, mot_de_passe}`` ou ``None``.
    """
    with connexion.cursor() as c:
        c.execute("SELECT id, nom, role, actif, mot_de_passe FROM utilisateurs WHERE nom = %s", (nom,))
        ligne = c.fetchone()
    return None if ligne is None else dict(zip(("id", "nom", "role", "actif", "mot_de_passe"), ligne))


def compte(connexion: psycopg.Connection, utilisateur_id: int) -> dict | None:
    """Compte sans l'empreinte du mot de passe.

    Args:
        connexion: Connexion à la base.
        utilisateur_id: Identifiant du compte.

    Returns:
        Le compte, ou ``None`` s'il n'existe pas.
    """
    with connexion.cursor() as c:
        c.execute(f"SELECT {', '.join(_CHAMPS)} FROM utilisateurs WHERE id = %s", (utilisateur_id,))
        ligne = c.fetchone()
    return None if ligne is None else dict(zip(_CHAMPS, ligne))


def lister_comptes(connexion: psycopg.Connection, maintenant: datetime) -> list[dict]:
    """Tous les comptes, avec l'indicateur « connecté » (session active, activité depuis moins de 15 min).

    Args:
        connexion: Connexion à la base.
        maintenant: Heure de référence.

    Returns:
        Les comptes triés par nom (dates au format ISO), sans empreinte de mot de passe.
    """
    with connexion.cursor() as c:
        c.execute(f"""SELECT {', '.join('u.' + x for x in _CHAMPS)},
                             EXISTS (SELECT 1 FROM sessions s WHERE s.utilisateur_id = u.id AND s.revoquee_le IS NULL
                                     AND s.expire_le > %(t)s AND s.derniere_activite > %(t)s - %(fenetre)s)
                      FROM utilisateurs u ORDER BY u.nom""", {"t": maintenant, "fenetre": FENETRE_CONNECTE})
        lignes = c.fetchall()
    comptes = []
    for ligne in lignes:
        d = dict(zip(_CHAMPS, ligne[:-1]))
        d.update({k: _iso(d[k]) for k in ("cree_le", "derniere_connexion", "derniere_activite")}, connecte=ligne[-1])
        comptes.append(d)
    return comptes


def nombre_admins_actifs(connexion: psycopg.Connection) -> int:
    """Nombre d'administrateurs actifs (il doit toujours en rester au moins un).

    Args:
        connexion: Connexion à la base.

    Returns:
        Le nombre de comptes administrateur actifs.
    """
    with connexion.cursor() as c:
        c.execute("SELECT count(*) FROM utilisateurs WHERE role = %s AND actif", (ADMINISTRATEUR,))
        return c.fetchone()[0]


def modifier_compte(connexion: psycopg.Connection, utilisateur_id: int, *, role: str | None = None,
                    actif: bool | None = None, mot_de_passe: str | None = None) -> None:
    """Change le rôle, l'état ou le mot de passe d'un compte, et **révoque toutes ses sessions**.

    Révoquer oblige le compte à se reconnecter : un rôle retiré ou un compte désactivé prend effet tout de suite.

    Args:
        connexion: Connexion à la base.
        utilisateur_id: Compte à modifier.
        role: Nouveau rôle, ou ``None`` pour ne pas le changer.
        actif: Nouvel état, ou ``None``.
        mot_de_passe: Nouveau mot de passe en clair, ou ``None``.

    Raises:
        ValueError: Rôle inconnu ou mot de passe trop court.
    """
    if role is not None and role not in ROLES:
        raise ValueError(f"Rôle inconnu : {role}")
    empreinte = mots_de_passe.hacher(mot_de_passe) if mot_de_passe is not None else None
    with connexion.transaction(), connexion.cursor() as c:
        c.execute("""UPDATE utilisateurs SET role = COALESCE(%s, role), actif = COALESCE(%s, actif),
                     mot_de_passe = COALESCE(%s, mot_de_passe) WHERE id = %s""",
                  (role, actif, empreinte, utilisateur_id))
        c.execute("UPDATE sessions SET revoquee_le = now() WHERE utilisateur_id = %s AND revoquee_le IS NULL",
                  (utilisateur_id,))


# --- Tentatives de connexion --------------------------------------------------------------------------

def noter_tentative(connexion: psycopg.Connection, nom: str, adresse: str, reussie: bool, maintenant: datetime) -> None:
    """Enregistre une tentative de connexion (réussie ou non).

    Args:
        connexion: Connexion à la base.
        nom: Nom tapé (même s'il n'existe pas).
        adresse: Adresse IP du client.
        reussie: Vrai si la connexion a réussi.
        maintenant: Heure de la tentative.
    """
    with connexion.cursor() as c:
        c.execute("INSERT INTO tentatives_connexion (nom, adresse, reussie, quand) VALUES (%s, %s, %s, %s)",
                  (nom, adresse, reussie, maintenant))


def echecs_recents(connexion: psycopg.Connection, nom: str, adresse: str, depuis: datetime) -> tuple[int, int]:
    """Échecs récents pour ce nom (depuis sa dernière réussite) et pour cette adresse.

    Args:
        connexion: Connexion à la base.
        nom: Nom tapé.
        adresse: Adresse IP du client.
        depuis: Début de la fenêtre (maintenant − 15 min).

    Returns:
        ``(échecs pour le nom, échecs pour l'adresse)``.
    """
    with connexion.cursor() as c:
        c.execute("""SELECT count(*) FROM tentatives_connexion WHERE nom = %(nom)s AND NOT reussie AND quand > GREATEST(
                         %(depuis)s, COALESCE((SELECT max(quand) FROM tentatives_connexion WHERE nom = %(nom)s AND reussie),
                                              %(depuis)s))""", {"nom": nom, "depuis": depuis})
        par_nom = c.fetchone()[0]
        c.execute("SELECT count(*) FROM tentatives_connexion WHERE adresse = %s AND NOT reussie AND quand > %s",
                  (adresse, depuis))
        return par_nom, c.fetchone()[0]


# --- Sessions -----------------------------------------------------------------------------------------

def ouvrir_session(connexion: psycopg.Connection, utilisateur_id: int, maintenant: datetime) -> str:
    """Ouvre une session de 8 h au plus et note la dernière connexion.

    Args:
        connexion: Connexion à la base.
        utilisateur_id: Compte qui se connecte.
        maintenant: Heure de connexion.

    Returns:
        Le jeton à placer dans le cookie (seule son empreinte est enregistrée).
    """
    jeton, empreinte = nouveau_jeton()
    with connexion.transaction(), connexion.cursor() as c:
        c.execute("""INSERT INTO sessions (jeton_empreinte, utilisateur_id, cree_le, expire_le, derniere_activite)
                     VALUES (%s, %s, %s, %s, %s)""", (empreinte, utilisateur_id, maintenant, maintenant + DUREE_MAX, maintenant))
        c.execute("UPDATE utilisateurs SET derniere_connexion = %s, derniere_activite = %s WHERE id = %s",
                  (maintenant, maintenant, utilisateur_id))
    return jeton


def lire_session(connexion: psycopg.Connection, jeton: str) -> tuple[EtatSession, dict] | None:
    """Session et compte associés à un jeton.

    Args:
        connexion: Connexion à la base.
        jeton: Valeur du cookie.

    Returns:
        ``(état de la session, {id, nom, role, actif})`` ou ``None`` si le jeton est inconnu.
    """
    with connexion.cursor() as c:
        c.execute("""SELECT s.cree_le, s.expire_le, s.derniere_activite, s.revoquee_le, u.id, u.nom, u.role, u.actif
                     FROM sessions s JOIN utilisateurs u ON u.id = s.utilisateur_id WHERE s.jeton_empreinte = %s""",
                  (empreinte_jeton(jeton),))
        ligne = c.fetchone()
    if ligne is None:
        return None
    return EtatSession(*ligne[:4]), dict(zip(("id", "nom", "role", "actif"), ligne[4:]))


def noter_activite(connexion: psycopg.Connection, jeton: str, utilisateur_id: int, maintenant: datetime) -> None:
    """Prolonge l'inactivité permise et met à jour la « dernière activité » du compte.

    Args:
        connexion: Connexion à la base.
        jeton: Valeur du cookie.
        utilisateur_id: Compte de la session.
        maintenant: Heure de la requête.
    """
    with connexion.transaction(), connexion.cursor() as c:
        c.execute("UPDATE sessions SET derniere_activite = %s WHERE jeton_empreinte = %s", (maintenant, empreinte_jeton(jeton)))
        c.execute("UPDATE utilisateurs SET derniere_activite = %s WHERE id = %s", (maintenant, utilisateur_id))


def revoquer_session(connexion: psycopg.Connection, jeton: str) -> None:
    """Ferme une session (déconnexion).

    Args:
        connexion: Connexion à la base.
        jeton: Valeur du cookie.
    """
    with connexion.cursor() as c:
        c.execute("UPDATE sessions SET revoquee_le = now() WHERE jeton_empreinte = %s AND revoquee_le IS NULL",
                  (empreinte_jeton(jeton),))
