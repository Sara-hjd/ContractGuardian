"""Connexion d'un compte : limite de tentatives, vérification du mot de passe, ouverture de session (D-036).

Place dans le projet : c'est la seule porte d'entrée de l'application. L'API ``POST /auth/connexion``
appelle ``connecter_compte`` ; le résultat est soit un jeton de session, soit un refus **sans détail**
(on ne dit jamais si c'est le nom ou le mot de passe qui est faux).
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

import psycopg

from cg.comptes import depot, mots_de_passe

MAX_ECHECS_NOM: int = 5
MAX_ECHECS_ADRESSE: int = 20
FENETRE_ECHECS: timedelta = timedelta(minutes=15)


class ConnexionRefusee(Exception):
    """Nom inconnu, mot de passe faux ou compte désactivé (même message dans les trois cas)."""


class TropDeTentatives(Exception):
    """Trop d'échecs récents : la connexion est bloquée pendant 15 minutes."""


@dataclass(frozen=True)
class SessionOuverte:
    """Résultat d'une connexion réussie.

    Attributes:
        jeton: Valeur à placer dans le cookie HttpOnly.
        compte: ``{id, nom, role}``.
    """

    jeton: str
    compte: dict


def connecter_compte(connexion: psycopg.Connection, nom: str, mot_de_passe: str, adresse: str,
                     maintenant: datetime) -> SessionOuverte:
    """Vérifie les identifiants et ouvre une session.

    Args:
        connexion: Connexion à la base.
        nom: Nom d'utilisateur tapé.
        mot_de_passe: Mot de passe tapé.
        adresse: Adresse IP du client (limite par adresse).
        maintenant: Heure de la tentative.

    Returns:
        La session ouverte.

    Raises:
        TropDeTentatives: 5 échecs pour ce nom (ou 20 pour cette adresse) dans les 15 dernières minutes ;
            le mot de passe n'est alors même pas vérifié.
        ConnexionRefusee: Identifiants faux ou compte désactivé.
    """
    nom = nom.strip().lower()
    echecs_nom, echecs_adresse = depot.echecs_recents(connexion, nom, adresse, maintenant - FENETRE_ECHECS)
    if echecs_nom >= MAX_ECHECS_NOM or echecs_adresse >= MAX_ECHECS_ADRESSE:
        raise TropDeTentatives()
    trouve = depot.compte_par_nom(connexion, nom)
    # Toujours vérifier une empreinte (un leurre si le nom est inconnu) : même durée de réponse dans tous les cas.
    correct = mots_de_passe.verifier(trouve["mot_de_passe"] if trouve else None, mot_de_passe)
    if not (correct and trouve["actif"]):
        depot.noter_tentative(connexion, nom, adresse, False, maintenant)
        raise ConnexionRefusee()
    depot.noter_tentative(connexion, nom, adresse, True, maintenant)
    jeton = depot.ouvrir_session(connexion, trouve["id"], maintenant)
    return SessionOuverte(jeton=jeton, compte={"id": trouve["id"], "nom": trouve["nom"], "role": trouve["role"]})
