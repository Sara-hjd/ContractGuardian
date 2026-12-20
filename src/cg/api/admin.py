"""Routes du tableau de bord administrateur (D-036, D-037) : fonctionnalités et métriques, qualité, gel, utilisation, comptes, traces, santé.

Place dans le projet : toutes ces routes exigent le rôle **administrateur** ; elles n'exposent aucun contenu
de contrat. Les résultats de modèles sont **lus** (``tableau_de_bord.py``), jamais recalculés.
"""

import secrets

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from cg.api import fiches_fonctionnalites, tableau_de_bord
from cg.api.securite import Utilisateur, connexion, exiger, maintenant
from cg.comptes import depot
from cg.comptes.droits import ADMINISTRATEUR

routeur = APIRouter(prefix="/admin", tags=["administration"])
ADMIN = exiger(ADMINISTRATEUR)


class NouveauCompte(BaseModel):
    """Compte à créer : nom et rôle (le mot de passe provisoire est tiré au hasard)."""

    nom: str = Field(pattern=r"^[a-z0-9._-]{3,40}$")
    role: str = Field(pattern="^(analyste|relecteur|administrateur)$")


class ModificationCompte(BaseModel):
    """Changement de rôle ou d'état d'un compte."""

    role: str | None = Field(default=None, pattern="^(analyste|relecteur|administrateur)$")
    actif: bool | None = None


def _mot_de_passe_provisoire() -> str:
    """Mot de passe aléatoire de 16 caractères, montré une seule fois à l'administrateur."""
    return secrets.token_urlsafe(12)


@routeur.get("/qualite")
def qualite(u: Utilisateur = Depends(ADMIN)) -> dict:
    """Qualité des modèles : validation et test (évalué une seule fois), méthodes, calibration, courbes MLflow."""
    return tableau_de_bord.qualite()


@routeur.get("/fonctionnalites")
def fonctionnalites(u: Utilisateur = Depends(ADMIN), c: psycopg.Connection = Depends(connexion)) -> dict:
    """Fiches F1 à F7 : métriques selon le référentiel de l'encadrant, résultats lus, essais, conformité (D-037)."""
    return fiches_fonctionnalites.fonctionnalites(c)


@routeur.get("/gel")
def registre_gel(u: Utilisateur = Depends(ADMIN)) -> dict:
    """Registre du gel D-031, avec vérification en direct des empreintes des modèles."""
    return tableau_de_bord.registre_gel()


@routeur.get("/utilisation")
def utilisation(jours: int = Query(default=30, ge=7, le=90), u: Utilisateur = Depends(ADMIN),
                c: psycopg.Connection = Depends(connexion)) -> dict:
    """Indicateurs d'usage, non scientifiques."""
    return tableau_de_bord.utilisation(c, jours)


@routeur.get("/traces")
def traces(limite: int = Query(default=50, ge=1, le=500), u: Utilisateur = Depends(ADMIN),
           c: psycopg.Connection = Depends(connexion)) -> dict:
    """Dernières traces et décisions de revue (métadonnées seulement)."""
    return tableau_de_bord.traces(c, limite)


@routeur.get("/sante")
def sante(u: Utilisateur = Depends(ADMIN), c: psycopg.Connection = Depends(connexion)) -> dict:
    """État de la base, de l'API et d'Ollama."""
    return tableau_de_bord.sante(c)


@routeur.get("/utilisateurs")
def lister(u: Utilisateur = Depends(ADMIN), c: psycopg.Connection = Depends(connexion)) -> dict:
    """Comptes : nom, rôle, état, dates ; « connecté » = activité depuis moins de 15 min."""
    return {"utilisateurs": depot.lister_comptes(c, maintenant())}


@routeur.post("/utilisateurs")
def creer(n: NouveauCompte, u: Utilisateur = Depends(ADMIN), c: psycopg.Connection = Depends(connexion)) -> dict:
    """Crée un compte avec un mot de passe provisoire, renvoyé **une seule fois**."""
    mot_de_passe = _mot_de_passe_provisoire()
    try:
        uid = depot.creer_utilisateur(c, n.nom, n.role, mot_de_passe)
    except psycopg.errors.UniqueViolation:
        raise HTTPException(status_code=409, detail="Ce nom d'utilisateur existe déjà.")
    compte = {k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in depot.compte(c, uid).items()}
    return {"compte": compte, "mot_de_passe_provisoire": mot_de_passe,
            "message": "Communiquez ce mot de passe provisoire à la personne : il ne sera plus affiché."}


@routeur.patch("/utilisateurs/{utilisateur_id}")
def modifier(utilisateur_id: int, m: ModificationCompte, u: Utilisateur = Depends(ADMIN),
             c: psycopg.Connection = Depends(connexion)) -> dict:
    """Change le rôle ou l'état d'un compte ; ses sessions sont fermées.

    Garde-fous : on ne modifie pas son propre compte ici, et il reste toujours un administrateur actif.
    """
    cible = depot.compte(c, utilisateur_id)
    if cible is None:
        raise HTTPException(status_code=404, detail="Compte introuvable.")
    if utilisateur_id == u.id:
        raise HTTPException(status_code=409, detail="Vous ne pouvez pas changer votre propre rôle ni vous désactiver.")
    perd_admin = cible["role"] == ADMINISTRATEUR and cible["actif"] and (
        (m.role is not None and m.role != ADMINISTRATEUR) or m.actif is False)
    if perd_admin and depot.nombre_admins_actifs(c) <= 1:
        raise HTTPException(status_code=409, detail="Il doit rester au moins un administrateur actif.")
    depot.modifier_compte(c, utilisateur_id, role=m.role, actif=m.actif)
    return {"compte": {k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in depot.compte(c, utilisateur_id).items()}}


@routeur.post("/utilisateurs/{utilisateur_id}/mot-de-passe")
def reinitialiser(utilisateur_id: int, u: Utilisateur = Depends(ADMIN), c: psycopg.Connection = Depends(connexion)) -> dict:
    """Remplace le mot de passe d'un compte par un mot de passe provisoire (renvoyé une seule fois)."""
    if depot.compte(c, utilisateur_id) is None:
        raise HTTPException(status_code=404, detail="Compte introuvable.")
    mot_de_passe = _mot_de_passe_provisoire()
    depot.modifier_compte(c, utilisateur_id, mot_de_passe=mot_de_passe)
    return {"mot_de_passe_provisoire": mot_de_passe,
            "message": "Communiquez ce mot de passe provisoire à la personne : il ne sera plus affiché."}
