"""Tests des métadonnées de provenance (D-028) sur un petit PDF fabriqué (aucune donnée réelle)."""

from pathlib import Path

import pymupdf

from cg.ingestion.metadonnees import est_titre, lire_metadonnees, rectangles_segment, section_segment, statut_page
from cg.ingestion.pdf import extraire_pdf, segmenter_pdf


def test_est_titre() -> None:
    assert est_titre("8. TERM AND TERMINATION.")
    assert est_titre("ARTICLE 12 Limitation of Liability")
    assert est_titre("12.3 Limitation of Liability")
    assert est_titre("CONFIDENTIALITY")
    assert not est_titre("The Supplier shall indemnify the Customer against all losses arising from a breach.")
    assert not est_titre("12.3 The Supplier shall not be liable for indirect losses. It shall pay damages.")


def test_statut_page() -> None:
    assert statut_page("") == "sans_texte"
    assert statut_page("Page 3") == "peu_de_texte"
    assert statut_page("x" * 300) == "texte"


def test_metadonnees_pdf(tmp_path: Path) -> None:
    chemin = tmp_path / "contrat.pdf"
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), "TERMINATION")
    page.insert_text((72, 120), "Either party may terminate this Agreement upon thirty days notice.")
    document.new_page()  # page blanche : sans texte (OCR nécessaire)
    document.save(chemin)
    texte = extraire_pdf(chemin, "contrat", mode="blocs")
    meta = lire_metadonnees(chemin, texte.texte)  # le texte reconstruit est identique, sinon ValueError
    assert meta.statuts == {1: "peu_de_texte", 2: "sans_texte"}
    segments = segmenter_pdf(texte)
    dernier = segments[-1]
    rectangles = rectangles_segment(meta, dernier.debut, dernier.fin)
    assert rectangles and all(r[0] == 1 for r in rectangles)
    x0, y0, x1, y1 = rectangles[0][1:]
    assert x0 < x1 and y0 < y1 and 100 < y1 < 130  # le bloc de la deuxième ligne
    assert section_segment(meta, dernier.debut) == "TERMINATION"
