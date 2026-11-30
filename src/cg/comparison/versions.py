"""Comparaison de deux versions d'un contrat (V1 / V2) : passages ajoutés, supprimés ou modifiés.

Place dans le projet : fonction demandée par le « CDC 360 » (extension dans le cahier de référence,
D-021), préparée par précaution en séance 4. Elle n'utilise **aucun nouveau modèle** : elle aligne les
segments des deux versions et réutilise les clauses déjà détectées (F2) pour dire quelle **famille**
est touchée. Chaque différence garde sa provenance dans les deux versions (page, positions : règle 1).

Méthode :
1. chaque segment est normalisé (minuscules, espaces) ;
2. ``difflib.SequenceMatcher`` aligne les deux suites de segments (blocs identiques, remplacés,
   supprimés, insérés) ;
3. dans un bloc remplacé, un segment de V1 et un de V2 forment une **modification** si leur
   similarité (ratio de ``difflib``) est ≥ 0,6 ; les autres sont des **suppressions** ou des **ajouts**.

Prudence : l'outil signale des **changements de texte**, il ne dit pas s'ils sont importants ni ce
qu'ils changent juridiquement.
"""

import difflib
import re
from dataclasses import dataclass, field

SIMILARITE_MIN_MODIFICATION: float = 0.6


@dataclass(frozen=True)
class SegmentVersion:
    """Un segment d'une version, avec sa provenance et les familles détectées.

    Attributes:
        segment_id: Identifiant en base.
        page: Page.
        debut: Position de début dans le texte de la version.
        fin: Position de fin.
        texte: Texte du segment.
        familles: Familles de clauses détectées par F2 sur ce segment.
    """

    segment_id: int
    page: int
    debut: int
    fin: int
    texte: str
    familles: tuple[str, ...] = ()


@dataclass
class Changement:
    """Une différence entre les deux versions.

    Attributes:
        type: ``"ajouté"``, ``"supprimé"`` ou ``"modifié"``.
        v1: Segment de V1 (``None`` pour un ajout).
        v2: Segment de V2 (``None`` pour une suppression).
        similarite: Ratio de similarité (modification seulement).
        mots_retires: Mots présents en V1 et absents en V2 (modification seulement, 30 au plus).
        mots_ajoutes: Mots présents en V2 et absents en V1 (modification seulement, 30 au plus).
    """

    type: str
    v1: SegmentVersion | None
    v2: SegmentVersion | None
    similarite: float | None = None
    mots_retires: list[str] = field(default_factory=list)
    mots_ajoutes: list[str] = field(default_factory=list)

    @property
    def familles(self) -> tuple[str, ...]:
        """Familles touchées (détectées dans l'une ou l'autre version)."""
        return tuple(sorted(set((self.v1.familles if self.v1 else ()) + (self.v2.familles if self.v2 else ()))))


def _normaliser(texte: str) -> str:
    return " ".join(texte.lower().split())


def _mots_differents(a: str, b: str) -> tuple[list[str], list[str]]:
    """Mots retirés et ajoutés entre deux textes (au niveau des mots, ordre conservé)."""
    mots_a, mots_b = re.findall(r"\S+", a), re.findall(r"\S+", b)
    retires, ajoutes = [], []
    for operation, i1, i2, j1, j2 in difflib.SequenceMatcher(None, mots_a, mots_b, autojunk=False).get_opcodes():
        if operation in ("replace", "delete"):
            retires += mots_a[i1:i2]
        if operation in ("replace", "insert"):
            ajoutes += mots_b[j1:j2]
    return retires[:30], ajoutes[:30]


def comparer(v1: list[SegmentVersion], v2: list[SegmentVersion]) -> list[Changement]:
    """Différences entre deux versions, dans l'ordre du texte.

    Args:
        v1: Segments de la première version, dans l'ordre du texte.
        v2: Segments de la seconde version, dans l'ordre du texte.

    Returns:
        Les changements (les segments identiques ne sont pas renvoyés).
    """
    a, b = [_normaliser(s.texte) for s in v1], [_normaliser(s.texte) for s in v2]
    changements: list[Changement] = []
    for operation, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if operation == "equal":
            continue
        if operation == "delete":
            changements += [Changement("supprimé", v1[i], None) for i in range(i1, i2)]
            continue
        if operation == "insert":
            changements += [Changement("ajouté", None, v2[j]) for j in range(j1, j2)]
            continue
        # Bloc remplacé : on apparie les segments les plus semblables (gloutonnement, dans l'ordre).
        libres = list(range(j1, j2))
        for i in range(i1, i2):
            meilleur = max(libres, key=lambda j: difflib.SequenceMatcher(None, a[i], b[j]).ratio(), default=None)
            ratio = difflib.SequenceMatcher(None, a[i], b[meilleur]).ratio() if meilleur is not None else 0.0
            if meilleur is not None and ratio >= SIMILARITE_MIN_MODIFICATION:
                libres.remove(meilleur)
                retires, ajoutes = _mots_differents(v1[i].texte, v2[meilleur].texte)
                changements.append(Changement("modifié", v1[i], v2[meilleur], round(ratio, 3), retires, ajoutes))
            else:
                changements.append(Changement("supprimé", v1[i], None))
        changements += [Changement("ajouté", None, v2[j]) for j in libres]
    return sorted(changements, key=lambda c: (c.v2.debut if c.v2 else c.v1.debut if c.v1 else 0))
