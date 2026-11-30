"""Script : compléter MLflow avec les prédictions de F3 et le registre du gel (séance 4, D-031).

Lancement, depuis la racine du projet, avec le .venv :

    PYTHONPATH=src .venv/bin/python -u evaluation/completer_mlflow.py

- **F3** : la règle d'alerte v1 (D-018), figée avant les annotations, et ses décisions sur les 47 paires
  (``docs/analyses/f3_alertes_v1_predictions.csv`` : références et décisions, sans texte) ; les mesures
  viendront après l'annotation humaine.
- **Gel** : modèles (empreintes), seuils et paramètres du RAG (``cg.gel``), et vérification des fichiers.
Aucun calcul de modèle ; rien n'est réglé. Test fermé.
"""

import csv
import json
import unicodedata
from collections import Counter
from pathlib import Path

import mlflow

from cg import gel

RACINE = Path(__file__).resolve().parents[1]
PREDICTIONS_F3 = RACINE / "docs" / "analyses" / "f3_alertes_v1_predictions.csv"


def _cle(texte: str) -> str:
    """Nom accepté par MLflow : lettres ASCII, chiffres et « _ » (les accents sont refusés)."""
    ascii_ = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode()
    return "".join(c if c.isalnum() else "_" for c in ascii_)


def main() -> None:
    """Deux exécutions MLflow : prédictions F3 (expérience « F3-alertes ») et gel (expérience « gel »)."""
    mlflow.set_tracking_uri(f"sqlite:///{RACINE / 'mlflow.db'}")
    with open(PREDICTIONS_F3, encoding="utf-8", newline="") as f:
        lignes = list(csv.DictReader(f))
    colonne = next(c for c in lignes[0] if c.startswith("alerte"))
    decisions = Counter(l[colonne] for l in lignes)
    mlflow.set_experiment("F3-alertes")
    with mlflow.start_run(run_name="regle-v1-predictions-47-paires"):
        mlflow.log_params({"regle": "v1 (D-018), figée avant les annotations", "paires": len(lignes),
                           "grille_annotation": "3 étiquettes (D-020)"})
        mlflow.log_metrics({"alertes": sum(v for k, v in decisions.items() if k.lower() in ("1", "true", "oui")),
                            "paires": len(lignes)})
        mlflow.log_artifact(str(PREDICTIONS_F3))
    print("F3 :", dict(decisions))

    etat = gel.verifier_modeles()
    mlflow.set_experiment("gel")
    with mlflow.start_run(run_name="gel-D031"):
        mlflow.log_params({"gel": gel.VERSION_GEL, **{_cle(f"seuil_{k}"): v for k, v in gel.SEUILS.items()},
                           **{f"empreinte_{n}": m["empreinte"] for n, m in gel.MODELES.items()}})
        mlflow.log_dict(gel.description(), "gel.json")
        mlflow.log_dict(etat, "verification_modeles.json")
        for fichier in ("requirements.txt", "requirements-lock.txt", "frontend/package-lock.json"):
            mlflow.log_artifact(str(RACINE / fichier))
    print("Gel :", json.dumps(etat, ensure_ascii=False))


if __name__ == "__main__":
    main()
