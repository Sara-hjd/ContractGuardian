"""Certitude affichée : score brut → probabilité calibrée (D-030).

Place dans le projet : les scores bruts des modèles sont trop optimistes (diagrammes de fiabilité,
``docs/analyses/calibration_validation.png``). La calibration de Platt, ajustée sur la validation CUAD
et le dev de ContractNLI, donne une **certitude** plus honnête, affichée à côté du score.
Elle ne change **aucune décision** : les seuils restent appliqués aux scores bruts.

Exemple : un segment de « responsabilité » au score brut 0,90 a une certitude d'environ 0,30
(sur la validation, à ce niveau de score, environ 3 segments sur 10 relèvent vraiment de la famille).
"""

import json
import math
from functools import lru_cache
from pathlib import Path

CHEMIN = Path(__file__).resolve().parents[2] / "models" / "calibration.json"


@lru_cache(maxsize=1)
def _calibreurs() -> dict[str, dict[str, float]]:
    """Paramètres adoptés (``evaluation/calibration_f2_nli.py``), ou vide si le fichier n'existe pas."""
    if not CHEMIN.exists():
        return {}
    return json.loads(CHEMIN.read_text(encoding="utf-8")).get("calibreurs", {})


def certitude(nom: str, score: float) -> float | None:
    """Probabilité calibrée correspondant à un score brut.

    Args:
        nom: Score calibré, par exemple ``"F2 durée"`` ou ``"F4 NLI (document)"``.
        score: Score brut entre 0 et 1.

    Returns:
        La certitude entre 0 et 1, ou ``None`` si aucun calibreur n'est disponible pour ce score.
    """
    parametres = _calibreurs().get(nom)
    if parametres is None:
        return None
    p = min(max(score, 1e-6), 1 - 1e-6)
    z = parametres["a"] * math.log(p / (1 - p)) + parametres["b"]
    return 1.0 / (1.0 + math.exp(-z))
