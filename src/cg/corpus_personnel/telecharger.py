"""Téléchargement du corpus personnel sur EDGAR, empreintes, et conversion HTML → PDF (D-034).

Place dans le projet : prépare les 10 contrats inédits de la démonstration. Le fichier HTML d'EDGAR est
gardé tel quel (``<cle>.htm``) ; un PDF est **généré localement** à partir de ce HTML (``<cle>.pdf``,
PyMuPDF) pour être importé dans l'application : même texte, mise en page différente de l'original.

Politique d'accès de la SEC : en-tête ``User-Agent`` avec une adresse de contact, lue dans la variable
``EDGAR_CONTACT`` de ``.env`` (jamais écrite dans le code, le manifeste ni le journal), et **une requête
toutes les 3 secondes** (la SEC tolère au plus 10 requêtes par seconde).

Lancement (depuis la racine du projet) :

    PYTHONPATH=src .venv/bin/python -m cg.corpus_personnel.telecharger                  # téléchargement + PDF
    PYTHONPATH=src .venv/bin/python -m cg.corpus_personnel.telecharger --regenerer-pdf   # PDF seulement
"""

import hashlib
import json
import time
import urllib.request
from datetime import date
from pathlib import Path

import pymupdf
from bs4 import BeautifulSoup

from cg.config import parametre
from cg.corpus_personnel.sources import CONTRATS

RACINE = Path(__file__).resolve().parents[3]
DOSSIER = RACINE / "data" / "raw" / "corpus_personnel"
PAUSE_S: float = 3.0


def _sha256(contenu: bytes) -> str:
    return hashlib.sha256(contenu).hexdigest()


BLOCS = ("p", "div", "li", "td", "th", "h1", "h2", "h3", "h4", "h5", "h6", "pre", "blockquote", "tr", "center")


def paragraphes_html(html: bytes) -> list[str]:
    """Texte du HTML d'EDGAR, paragraphe par paragraphe (blocs « feuilles », coupés aux sauts de ligne).

    Args:
        html: Contenu HTML téléchargé.

    Returns:
        Les paragraphes, dans l'ordre de lecture, espaces normalisés.
    """
    soupe = BeautifulSoup(html, "html.parser")
    for balise in soupe(["script", "style", "img", "head"]):
        balise.decompose()
    for br in soupe.find_all("br"):
        br.replace_with("\n")
    paragraphes = []
    for element in (soupe.body or soupe).find_all(BLOCS):
        if element.find(BLOCS):
            # Texte placé directement dans ce bloc, hors de ses sous-blocs (sinon il serait perdu).
            direct = "".join(str(x) for x in element.find_all(string=True, recursive=False))
            morceaux = direct.split("\n")
        else:
            morceaux = element.get_text("").split("\n")
        paragraphes += [" ".join(m.split()) for m in morceaux if m.strip()]
    return paragraphes


def html_vers_pdf(html: bytes, chemin_pdf: Path) -> int:
    """Génère un PDF A4 à partir du texte du HTML d'EDGAR (texte conservé ; mise en forme simplifiée).

    Les pièces EDGAR fixent souvent des largeurs plus grandes qu'une page, et certains blocs font plusieurs
    pages : rendus tels quels, une partie du texte était perdue. On écrit donc un paragraphe HTML simple
    par paragraphe du document, que le moteur de mise en page peut répartir sur plusieurs pages.

    Args:
        html: Contenu HTML téléchargé.
        chemin_pdf: PDF à écrire.

    Returns:
        Le nombre de pages du PDF.
    """
    from html import escape
    corps = "".join(f"<p>{escape(p)}</p>" for p in paragraphes_html(html))
    histoire = pymupdf.Story(html=corps, user_css="body{font-family:serif;font-size:10pt} p{margin:0 0 6pt 0}")
    ecrivain = pymupdf.DocumentWriter(str(chemin_pdf))
    zone = pymupdf.paper_rect("a4") + (54, 54, -54, -54)
    encore, pages = True, 0
    while encore:
        appareil = ecrivain.begin_page(pymupdf.paper_rect("a4"))
        encore, _ = histoire.place(zone)
        histoire.draw(appareil)
        ecrivain.end_page()
        pages += 1
    ecrivain.close()
    return pages


def regenerer_pdf() -> None:
    """Regénère les PDF à partir des HTML déjà téléchargés (sans nouvelle requête à EDGAR) et met à jour le manifeste."""
    manifeste = json.loads((DOSSIER / "manifeste.json").read_text(encoding="utf-8"))
    for c in CONTRATS:
        html = (DOSSIER / f"{c.cle}.htm").read_bytes()
        assert _sha256(html) == manifeste[c.cle]["sha256_html"], c.cle  # HTML d'origine inchangé
        manifeste[c.cle]["pages_pdf"] = html_vers_pdf(html, DOSSIER / f"{c.cle}.pdf")
        manifeste[c.cle]["sha256_pdf"] = _sha256((DOSSIER / f"{c.cle}.pdf").read_bytes())
    (DOSSIER / "manifeste.json").write_text(json.dumps(manifeste, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> None:
    """Télécharge les 10 contrats validés, calcule les empreintes, génère les PDF, écrit le manifeste."""
    contact = parametre("EDGAR_CONTACT", "")
    if "@" not in contact:
        raise SystemExit("EDGAR_CONTACT absent de .env : adresse de contact requise par la SEC.")
    entetes = {"User-Agent": f"ContractGuardian projet academique {contact}", "Accept-Encoding": "identity"}
    DOSSIER.mkdir(parents=True, exist_ok=True)
    manifeste = {}
    for c in CONTRATS:
        time.sleep(PAUSE_S)
        with urllib.request.urlopen(urllib.request.Request(c.url, headers=entetes), timeout=60) as reponse:
            html = reponse.read()
        if b"Undeclared Automated Tool" in html:
            raise SystemExit(f"Refus de la SEC pour {c.cle} : vérifier EDGAR_CONTACT.")
        (DOSSIER / f"{c.cle}.htm").write_bytes(html)
        pages = html_vers_pdf(html, DOSSIER / f"{c.cle}.pdf")
        texte = " ".join(BeautifulSoup(html, "html.parser").get_text(" ").split())
        manifeste[c.cle] = {"numero": c.numero, "url": c.url, "telecharge_le": date.today().isoformat(),
                            "sha256_html": _sha256(html), "octets_html": len(html), "mots": len(texte.split()),
                            "sha256_pdf": _sha256((DOSSIER / f"{c.cle}.pdf").read_bytes()), "pages_pdf": pages,
                            "conversion": f"texte du HTML d'EDGAR (paragraphes) → PDF par PyMuPDF {pymupdf.VersionBind} (Story, A4)"}
        print(f"{c.numero:>2} {c.cle:45} {len(html):>8} octets  {manifeste[c.cle]['mots']:>6} mots  {pages:>3} pages PDF", flush=True)
    (DOSSIER / "manifeste.json").write_text(json.dumps(manifeste, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    import sys
    regenerer_pdf() if "--regenerer-pdf" in sys.argv else main()
