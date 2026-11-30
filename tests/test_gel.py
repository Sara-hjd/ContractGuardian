"""Le code applique exactement les seuils figés par D-031 (et les modèles présents sont conformes)."""

import pytest

from cg import gel
from cg.api import services
from cg.comparison.versions import SIMILARITE_MIN_MODIFICATION
from cg.extraction.pipeline import SEUILS as SEUILS_F2
from cg.recherche.graphe import LONGUEUR_MIN_CITATION
from cg.recherche.verification_nli import SEUIL_NLI_RAG


def test_seuils_du_code_egaux_au_gel() -> None:
    for famille, seuil in SEUILS_F2.items():
        assert gel.SEUILS[f"F2 {famille}"] == seuil
    assert (gel.SEUILS["F4 seuil document"], gel.SEUILS["F4 seuil évidence"]) == services.SEUILS_NLI
    assert gel.SEUILS["F5 extractif (similarité)"] == services.SEUIL_EXTRACTIF
    assert gel.SEUILS["F5 vérification NLI"] == SEUIL_NLI_RAG
    assert gel.SEUILS["F5 citation minimale (caractères)"] == LONGUEUR_MIN_CITATION
    assert gel.SEUILS["Comparaison V1/V2 (similarité « modifié »)"] == SIMILARITE_MIN_MODIFICATION


def test_modeles_presents_conformes() -> None:
    etat = gel.verifier_modeles()
    if all(v == "absent" for v in etat.values()):
        pytest.skip("modèles absents (machine sans models/)")
    assert "DIFFÉRENT" not in etat.values(), etat
