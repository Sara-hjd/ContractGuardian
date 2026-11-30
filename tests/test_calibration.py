"""Tests de la certitude calibrée (D-030), avec un fichier de paramètres temporaire."""

import json

from cg import calibration


def test_certitude(tmp_path, monkeypatch) -> None:
    chemin = tmp_path / "calibration.json"
    chemin.write_text(json.dumps({"calibreurs": {"F2 durée": {"a": 1.0, "b": 0.0}, "X": {"a": 1.0, "b": -2.0}}}))
    monkeypatch.setattr(calibration, "CHEMIN", chemin)
    calibration._calibreurs.cache_clear()
    assert abs(calibration.certitude("F2 durée", 0.8) - 0.8) < 1e-9  # a = 1, b = 0 : identité
    assert calibration.certitude("X", 0.9) < 0.9                       # b < 0 : moins optimiste
    assert calibration.certitude("inconnu", 0.9) is None
    calibration._calibreurs.cache_clear()
