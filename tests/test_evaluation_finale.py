"""Le test reste fermé tant que D-033 n'est pas signée (verrou de l'évaluation finale, règle 2)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "evaluation"))
evaluation_finale = pytest.importorskip("evaluation_finale")


def test_test_ferme_sans_signature(monkeypatch) -> None:
    monkeypatch.setattr(evaluation_finale.gel, "verifier_modeles", lambda: {"m": "conforme"})
    monkeypatch.setattr(evaluation_finale, "signature_d033", lambda: None)
    with pytest.raises(SystemExit, match="Test FERMÉ"):
        evaluation_finale.verifier_verrous("test", ouvrir_test=True)
    monkeypatch.setattr(evaluation_finale, "signature_d033", lambda: "Sara-hjd, le 2026-12-01")
    with pytest.raises(SystemExit, match="Test FERMÉ"):
        evaluation_finale.verifier_verrous("test", ouvrir_test=False)  # la signature seule ne suffit pas
    assert evaluation_finale.verifier_verrous("test", ouvrir_test=True) == "Sara-hjd, le 2026-12-01"
    assert evaluation_finale.verifier_verrous("val", ouvrir_test=False) is None


def test_modeles_non_conformes(monkeypatch) -> None:
    monkeypatch.setattr(evaluation_finale.gel, "verifier_modeles", lambda: {"m": "DIFFÉRENT"})
    with pytest.raises(SystemExit, match="non conformes"):
        evaluation_finale.verifier_verrous("val", ouvrir_test=False)


def test_signature_d033_par_sara() -> None:
    # D-033 a été signée par Sara le 2026-11-30 (commit 008723f), avant l'exécution unique du test.
    assert evaluation_finale.signature_d033() == "Sara Hajdaoui (Sara-hjd), le 2026-11-30"
