"""Tests de la comparaison V1 / V2 sur deux petites versions inventées."""

from cg.comparison.versions import SegmentVersion, comparer


def _s(i: int, texte: str, familles: tuple[str, ...] = ()) -> SegmentVersion:
    return SegmentVersion(i, 1, i * 100, i * 100 + len(texte), texte, familles)


def test_comparer_ajout_suppression_modification() -> None:
    v1 = [_s(1, "This Agreement is made between A and B."),
          _s(2, "Either party may terminate this Agreement upon thirty (30) days notice.", ("résiliation",)),
          _s(3, "This Agreement is governed by the laws of New York.")]
    v2 = [_s(11, "This Agreement is made between A and B."),
          _s(12, "Either party may terminate this Agreement upon sixty (60) days notice.", ("résiliation",)),
          _s(13, "In no event shall either party be liable for indirect damages.", ("responsabilité",))]
    changements = comparer(v1, v2)
    types = sorted(c.type for c in changements)
    assert types == ["ajouté", "modifié", "supprimé"]
    modif = next(c for c in changements if c.type == "modifié")
    assert modif.familles == ("résiliation",) and modif.v1.segment_id == 2 and modif.v2.segment_id == 12
    assert "thirty" in modif.mots_retires and "sixty" in modif.mots_ajoutes
    ajout = next(c for c in changements if c.type == "ajouté")
    assert ajout.familles == ("responsabilité",) and ajout.v1 is None


def test_versions_identiques() -> None:
    v = [_s(1, "Same text."), _s(2, "Same   TEXT again.")]
    assert comparer(v, [_s(3, "same text."), _s(4, "Same text again.")]) == []
