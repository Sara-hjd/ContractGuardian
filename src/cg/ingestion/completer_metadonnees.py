"""Script : compléter les métadonnées (statut, section, rectangles) des contrats déjà en base (D-028).

Place dans le projet : les contrats CUAD ont été importés avant D-028 ; ce script relit leur PDF et
remplit les nouvelles colonnes (``db/init/004_metadonnees.sql``) **sans toucher au texte ni aux
segments**. Les contrats importés par l'application avant D-028 n'ont pas gardé leur PDF : seul le
statut des pages est calculé (à partir du texte), sans rectangles.

Lancement (base démarrée) :

    PYTHONPATH=src .venv/bin/python -m cg.ingestion.completer_metadonnees
"""

from pathlib import Path

from cg.ingestion.metadonnees import enregistrer_metadonnees, lire_metadonnees, statut_page
from cg.ingestion.pdf import trouver_pdf
from cg.stockage.connexion import connecter

RACINE = Path(__file__).resolve().parents[3]
DOSSIER_PDF = RACINE / "data" / "raw" / "cuad" / "CUAD_v1" / "full_contract_pdf"


def main() -> None:
    """Complète chaque contrat ; s'arrête sur le premier texte reconstruit différent (sécurité)."""
    with connecter() as connexion:
        with connexion.cursor() as c:
            c.execute("SELECT id, titre, source, texte_complet FROM contrats ORDER BY id")
            contrats = c.fetchall()
        segments = 0
        for n, (cid, titre, source, texte) in enumerate(contrats, start=1):
            if source == "cuad":
                segments += enregistrer_metadonnees(connexion, cid, lire_metadonnees(trouver_pdf(DOSSIER_PDF, titre), texte))
            else:
                with connexion.transaction(), connexion.cursor() as c:
                    c.execute("SELECT numero, debut, fin FROM pages WHERE contrat_id = %s", (cid,))
                    for numero, d, f in c.fetchall():
                        statut = statut_page(texte[d:f])
                        c.execute("UPDATE pages SET statut_extraction = %s WHERE contrat_id = %s AND numero = %s",
                                  (statut, cid, numero))
                        c.execute("UPDATE segments SET statut_extraction = %s WHERE contrat_id = %s AND page = %s",
                                  (statut, cid, numero))
            if n % 50 == 0:
                print(f"  {n} contrats", flush=True)
    print(f"{len(contrats)} contrats ; {segments} segments CUAD complétés (texte et découpage inchangés).")


if __name__ == "__main__":
    main()
