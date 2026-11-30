"""Métadonnées des pages et des segments : statut d'extraction, section, rectangles (F1, F6, D-028).

Place dans le projet : complète la provenance des segments (règle 1) **sans changer le texte ni le
découpage** (les modèles restent valables). Pour chaque contrat, on relit le PDF en mode « blocs »
(comme ``cg.ingestion.pdf``, D-008) et on retrouve la place de chaque **bloc** PyMuPDF dans le texte
complet. On en déduit :

- pour chaque **page** : son **statut d'extraction** (``texte``, ``peu_de_texte`` ou ``sans_texte`` =
  page sans texte, qu'il faudrait passer à l'OCR) et ses **dimensions** (pour l'affichage) ;
- pour chaque **segment** : les **rectangles** des blocs qu'il recouvre (pour le surlignage dans le
  PDF), le statut de sa page, et sa **section** (le dernier titre repéré avant lui).

Sécurité : le texte reconstruit à partir des blocs doit être **identique** au texte complet déjà en
base ; sinon on s'arrête (``ValueError``), plutôt que d'enregistrer des rectangles faux.

Repérage des titres (heuristique, limites dans D-028) : un bloc court (≤ 120 caractères, une ou deux
lignes) est un titre s'il commence par « ARTICLE », « SECTION » ou une numérotation (« 5. », « 5.1 »,
« IV. ») suivie d'un intitulé sans point final, ou s'il est entièrement en majuscules.
"""

import re
from dataclasses import dataclass, field
from pathlib import Path

import pymupdf

from cg.ingestion.pdf import SEPARATEUR_PAGES

SEUIL_PEU_DE_TEXTE: int = 200  # caractères : en dessous, la page est probablement scannée en partie
LONGUEUR_MAX_TITRE: int = 120
_TITRE_NUMEROTE = re.compile(
    r"^(?:(?:ARTICLE|Article|SECTION|Section)\s+[\dIVXLC]+[.:]?|\d{1,2}(?:\.\d{1,2})*\.?|[IVXLC]{1,6}\.)\s+"
    r"[A-Z][^.;]{1,100}\.?$")


@dataclass(frozen=True)
class Bloc:
    """Un bloc de texte PyMuPDF et sa place dans le texte complet.

    Attributes:
        page: Numéro de page (à partir de 1).
        debut: Position de début dans le texte complet.
        fin: Position de fin.
        rectangle: (x0, y0, x1, y1) en points PDF (origine en haut à gauche).
        texte: Texte du bloc (tel qu'il figure dans le texte complet).
    """

    page: int
    debut: int
    fin: int
    rectangle: tuple[float, float, float, float]
    texte: str


@dataclass
class MetadonneesPdf:
    """Blocs, statut et dimensions des pages d'un PDF.

    Attributes:
        blocs: Les blocs, dans l'ordre du texte complet.
        statuts: Numéro de page -> statut d'extraction.
        dimensions: Numéro de page -> (largeur, hauteur) en points.
        titres: Positions et intitulés des titres repérés.
    """

    blocs: list[Bloc] = field(default_factory=list)
    statuts: dict[int, str] = field(default_factory=dict)
    dimensions: dict[int, tuple[float, float]] = field(default_factory=dict)
    titres: list[tuple[int, str]] = field(default_factory=list)


def est_titre(texte: str) -> bool:
    """Heuristique : ce bloc est-il un titre de section ?

    Args:
        texte: Texte du bloc.

    Returns:
        Vrai pour « ARTICLE 5 TERMINATION », « 12.3 Limitation of Liability », « CONFIDENTIALITY »…
    """
    texte = texte.strip()
    if not texte or len(texte) > LONGUEUR_MAX_TITRE or texte.count("\n") > 1:
        return False
    une_ligne = " ".join(texte.split())
    if _TITRE_NUMEROTE.match(une_ligne):
        return True
    lettres = [c for c in une_ligne if c.isalpha()]
    return len(lettres) >= 4 and all(c.isupper() for c in lettres) and not une_ligne.endswith(",")


def statut_page(texte_page: str) -> str:
    """Statut d'extraction d'une page d'après la quantité de texte extrait."""
    n = len(texte_page.strip())
    return "sans_texte" if n == 0 else ("peu_de_texte" if n < SEUIL_PEU_DE_TEXTE else "texte")


def lire_metadonnees(chemin: Path, texte_complet: str) -> MetadonneesPdf:
    """Relit un PDF en mode blocs et place chaque bloc dans le texte complet déjà extrait.

    Args:
        chemin: Fichier PDF.
        texte_complet: Texte complet enregistré (``contrats.texte_complet``), extrait en mode blocs.

    Returns:
        Les blocs avec leurs positions et rectangles, le statut et les dimensions des pages, les titres.

    Raises:
        ValueError: Si le texte reconstruit diffère du texte complet (version de PyMuPDF ou PDF différent).
    """
    meta = MetadonneesPdf()
    morceaux: list[str] = []
    position = 0
    with pymupdf.open(chemin) as document:
        for numero, page in enumerate(document, start=1):
            if numero > 1:
                morceaux.append(SEPARATEUR_PAGES)
                position += len(SEPARATEUR_PAGES)
            meta.dimensions[numero] = (float(page.rect.width), float(page.rect.height))
            # Même règle que cg.ingestion.pdf._texte_page (mode « blocs ») : blocs de texte (type 0),
            # sauts de ligne retirés aux bords, blocs vides ignorés, séparés par une ligne vide.
            blocs = [(b[:4], b[4].strip("\n")) for b in page.get_text("blocks") if b[6] == 0]
            blocs = [(r, t) for r, t in blocs if t.strip()]
            debut_page = position
            for i, (rectangle, texte) in enumerate(blocs):
                if i > 0:
                    morceaux.append(SEPARATEUR_PAGES)
                    position += len(SEPARATEUR_PAGES)
                meta.blocs.append(Bloc(numero, position, position + len(texte),
                                       tuple(round(float(x), 1) for x in rectangle), texte))
                if est_titre(texte):
                    meta.titres.append((position, " ".join(texte.split())))
                morceaux.append(texte)
                position += len(texte)
            meta.statuts[numero] = statut_page(texte_complet[debut_page:position])
    if "".join(morceaux) != texte_complet:
        raise ValueError(f"Texte reconstruit différent du texte enregistré : {chemin.name}")
    return meta


def rectangles_segment(meta: MetadonneesPdf, debut: int, fin: int) -> list[list[float]]:
    """Rectangles des blocs recouverts par un segment, chacun avec sa page : [page, x0, y0, x1, y1].

    Args:
        meta: Métadonnées du PDF.
        debut: Début du segment dans le texte complet.
        fin: Fin du segment.

    Returns:
        La liste des rectangles (vide si aucun bloc ne recouvre le segment).
    """
    return [[b.page, *b.rectangle] for b in meta.blocs if b.debut < fin and debut < b.fin]


def section_segment(meta: MetadonneesPdf, debut: int) -> str | None:
    """Intitulé du dernier titre placé au début du segment ou avant (``None`` s'il n'y en a pas)."""
    avant = [t for p, t in meta.titres if p <= debut]
    return avant[-1] if avant else None


def enregistrer_metadonnees(connexion, contrat_id: int, meta: MetadonneesPdf) -> int:
    """Écrit statut et dimensions des pages, section, statut et rectangles des segments d'un contrat.

    Args:
        connexion: Connexion psycopg (autocommit) ; l'écriture se fait en une transaction.
        contrat_id: Contrat à compléter.
        meta: Métadonnées lues dans son PDF (``lire_metadonnees``).

    Returns:
        Le nombre de segments complétés.
    """
    import json

    with connexion.transaction(), connexion.cursor() as c:
        c.executemany("UPDATE pages SET statut_extraction = %s, largeur = %s, hauteur = %s "
                      "WHERE contrat_id = %s AND numero = %s",
                      [(meta.statuts[n], meta.dimensions[n][0], meta.dimensions[n][1], contrat_id, n)
                       for n in meta.statuts])
        c.execute("SELECT id, debut, fin, page FROM segments WHERE contrat_id = %s", (contrat_id,))
        segments = c.fetchall()
        c.executemany("UPDATE segments SET section = %s, statut_extraction = %s, rectangles = %s::jsonb WHERE id = %s",
                      [(section_segment(meta, d), meta.statuts.get(p), json.dumps(rectangles_segment(meta, d, f)), sid)
                       for sid, d, f, p in segments])
    return len(segments)
