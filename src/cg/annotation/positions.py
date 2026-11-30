"""Outil : retrouver la page et les positions d'un extrait dans un contrat ou une source explicative (F5).

Place dans le projet : les fichiers d'annotation ne contiennent jamais de texte de contrat (D-003).
Pour indiquer où se trouve la réponse à une question, l'annotateur colle ici l'extrait (copié depuis
le contrat) ; l'outil renvoie **page, début, fin** à recopier dans le fichier d'annotation.

Lancement (base démarrée) :

    PYTHONPATH=src .venv/bin/python -m cg.annotation.positions --titre "TITRE CUAD" --extrait "texte copié"
    PYTHONPATH=src .venv/bin/python -m cg.annotation.positions --source wp-indemnity --extrait "texte copié"

``--source`` (D-027) : clé d'une source du corpus explicatif (``cg.explicatif.sources``), pour les
questions de définition ; la page est vide pour une page web (pas de pages).
"""

import argparse

from cg.ingestion.alignement import aligner, normaliser
from cg.stockage.connexion import connecter


def main() -> None:
    """Cherche l'extrait (correspondance exacte après normalisation, D-007) et affiche ses positions."""
    parseur = argparse.ArgumentParser(description="Positions d'un extrait dans un contrat de la base.")
    cible = parseur.add_mutually_exclusive_group(required=True)
    cible.add_argument("--titre", help="titre CUAD exact du contrat")
    cible.add_argument("--source", help="clé d'une source explicative (questions de définition, D-027)")
    parseur.add_argument("--extrait", required=True)
    arguments = parseur.parse_args()
    if arguments.source:
        _positions_source(arguments.source, arguments.extrait)
        return
    with connecter() as connexion, connexion.cursor() as curseur:
        curseur.execute("SELECT id, texte_complet FROM contrats WHERE titre = %s", (arguments.titre,))
        ligne = curseur.fetchone()
        if ligne is None:
            raise SystemExit("Contrat introuvable dans la base (vérifier le titre exact).")
        contrat_id, texte = ligne
        position = aligner(arguments.extrait, normaliser(texte, "etendue"), "etendue")
        if position is None:
            raise SystemExit("Extrait introuvable mot pour mot : recopier un passage plus court et exact.")
        debut, fin = position
        curseur.execute("SELECT numero FROM pages WHERE contrat_id = %s AND debut <= %s AND %s < fin",
                        (contrat_id, debut, debut))
        page = curseur.fetchone()
    print(f"page={page[0] if page else '?'} debut={debut} fin={fin}")


def _positions_source(cle: str, extrait: str) -> None:
    """Positions d'un extrait dans une source explicative (page pour un PDF, vide sinon)."""
    with connecter() as connexion, connexion.cursor() as curseur:
        curseur.execute("SELECT id, texte_complet FROM sources_explicatives WHERE cle = %s", (cle,))
        ligne = curseur.fetchone()
        if ligne is None:
            raise SystemExit("Source introuvable (clés : src/cg/explicatif/sources.py).")
        source_id, texte = ligne
        position = aligner(extrait, normaliser(texte, "etendue"), "etendue")
        if position is None:
            raise SystemExit("Extrait introuvable mot pour mot : recopier un passage plus court et exact.")
        debut, fin = position
        curseur.execute("""SELECT page FROM segments_explicatifs WHERE source_id = %s AND debut <= %s
                           ORDER BY debut DESC LIMIT 1""", (source_id, debut))
        page = curseur.fetchone()
    print(f"page={page[0] if page and page[0] is not None else ''} debut={debut} fin={fin}")


if __name__ == "__main__":
    main()
