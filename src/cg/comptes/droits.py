"""Rôles et droits de l'application (D-036) : une seule source de vérité, utilisée par l'API.

Place dans le projet : l'API appelle ces fonctions sur **chaque** route ; l'interface ne fait que masquer
ce que l'API refuserait de toute façon. Trois rôles :

- **analyste** : importe ses contrats et n'accède qu'à eux ; peut marquer « à vérifier » ;
- **relecteur** : comme l'analyste, plus les contrats de l'équipe (une seule équipe par installation) et le
  passage à « vérifié » ou « rejeté » ;
- **administrateur** : tableau de bord, comptes, traces (métadonnées) ; jamais le contenu des contrats.
"""

ANALYSTE, RELECTEUR, ADMINISTRATEUR = "analyste", "relecteur", "administrateur"
ROLES: tuple[str, ...] = (ANALYSTE, RELECTEUR, ADMINISTRATEUR)
ROLES_LECTEURS: tuple[str, ...] = (ANALYSTE, RELECTEUR)  # rôles qui lisent et analysent des contrats
STATUTS: tuple[str, ...] = ("a_verifier", "verifie", "rejete")


def peut_lire_contrat(role: str, utilisateur_id: int, proprietaire_id: int | None) -> bool:
    """Le compte peut-il ouvrir ce contrat (document, clauses, questions, export…) ?

    Args:
        role: Rôle du compte.
        utilisateur_id: Identifiant du compte.
        proprietaire_id: Propriétaire du contrat (``None`` : contrat sans propriétaire, par exemple CUAD).

    Returns:
        Vrai pour le propriétaire ; pour un relecteur, vrai pour tout contrat importé de l'équipe.
    """
    if role == RELECTEUR:
        return proprietaire_id is not None
    if role == ANALYSTE:
        return proprietaire_id is not None and proprietaire_id == utilisateur_id
    return False


def peut_changer_statut(role: str, nouveau_statut: str) -> bool:
    """Le compte peut-il donner ce statut à une clause, une alerte ou une réponse ?

    L'accès au contrat lui-même est vérifié à part (``peut_lire_contrat``).

    Args:
        role: Rôle du compte.
        nouveau_statut: ``a_verifier``, ``verifie`` ou ``rejete``.

    Returns:
        Analyste : seulement « à vérifier » (cahier des charges F6) ; relecteur : les trois statuts.
    """
    if nouveau_statut not in STATUTS:
        return False
    if role == RELECTEUR:
        return True
    return role == ANALYSTE and nouveau_statut == "a_verifier"
