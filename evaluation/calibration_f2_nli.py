"""Script : calibration des scores de F2 et du NLI de F4 (D-030), sur la validation et le dev.

Lancement, depuis la racine du projet, avec le .venv :

    PYTHONPATH=src .venv/bin/python -u evaluation/calibration_f2_nli.py

Méthode (écrite dans D-030 avant le calcul) : Platt (régression logistique sur le logit du score),
validation croisée à 2 plis **par contrat** (graine 0) ; ECE (10 intervalles) et Brier avant / après,
sur données non vues ; un calibreur est adopté si l'ECE diminue, puis réajusté sur toutes les données ;
il sert **seulement à afficher une certitude** (aucune décision ne change). Test fermé.

Sorties : tableau, diagrammes de fiabilité ``docs/analyses/calibration_validation.png``, paramètres
adoptés dans ``models/calibration.json`` (jamais commité), exécution MLflow.
"""

import json
import random
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import mlflow  # noqa: E402
import numpy as np  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from transformers import AutoModelForSequenceClassification, AutoTokenizer  # noqa: E402

from cg.datasets.contractnli import annotations_confidentialite, charger_contractnli  # noqa: E402
from cg.datasets.cuad import categories_par_segment  # noqa: E402
from cg.datasets.segments import charger_segments, etiquettes  # noqa: E402
from cg.extraction.pipeline import ExtracteurClauses  # noqa: E402
from cg.extraction.transformer import choisir_appareil, predire_probas  # noqa: E402
from cg.ingestion.segmentation import segmenter  # noqa: E402
from cg.nli.modele import decider, probas_paires  # noqa: E402
from cg.nli.paires import paires_document  # noqa: E402

RACINE = Path(__file__).resolve().parents[1]
CHEMIN_SEGMENTS = RACINE / "data" / "processed" / "cuad_pdf_segments_fusion0.jsonl"
CHEMIN_NLI = RACINE / "data" / "raw" / "contractnli" / "contract-nli.zip"
SEUIL_DOCUMENT_NLI = 0.85  # D-014
NB_INTERVALLES = 10


def ece(probas: np.ndarray, y: np.ndarray) -> float:
    """Erreur de calibration attendue : écart moyen (pondéré) entre score et fréquence observée.

    Args:
        probas: Scores entre 0 et 1.
        y: Résultats observés (0 ou 1).

    Returns:
        L'ECE sur 10 intervalles égaux (0 = parfaitement calibré).
    """
    bords = np.linspace(0, 1, NB_INTERVALLES + 1)
    indices = np.clip(np.digitize(probas, bords[1:-1]), 0, NB_INTERVALLES - 1)
    return float(sum(abs(probas[indices == k].mean() - y[indices == k].mean()) * (indices == k).mean()
                     for k in range(NB_INTERVALLES) if (indices == k).any()))


def _logit(p: np.ndarray) -> np.ndarray:
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p)).reshape(-1, 1)


def platt(p: np.ndarray, y: np.ndarray) -> LogisticRegression:
    """Ajuste un calibreur de Platt (C élevé : presque pas de régularisation)."""
    return LogisticRegression(C=1e4).fit(_logit(p), y.astype(int))


def croiser(p: np.ndarray, y: np.ndarray, groupes: list[str]) -> np.ndarray:
    """Probabilités calibrées sur données non vues : 2 plis par contrat (graine 0)."""
    contrats = sorted(set(groupes))
    random.Random(0).shuffle(contrats)
    pli = {c: i % 2 for i, c in enumerate(contrats)}
    plis = np.array([pli[g] for g in groupes])
    sortie = np.zeros(len(p))
    for k in (0, 1):
        apprendre, mesurer = plis != k, plis == k
        if len(set(y[apprendre])) < 2:
            sortie[mesurer] = p[mesurer]  # pas assez d'exemples pour calibrer
            continue
        sortie[mesurer] = platt(p[apprendre], y[apprendre]).predict_proba(_logit(p[mesurer]))[:, 1]
    return sortie


def scores_f2() -> dict[str, tuple[np.ndarray, np.ndarray, list[str]]]:
    """(scores, étiquettes, contrats) pour chaque famille, avec les modèles retenus (D-012, D-013)."""
    val = charger_segments(CHEMIN_SEGMENTS, {"val"})
    y = etiquettes(val)
    probas = ExtracteurClauses().probabilites(val["texte"].tolist())
    resultat = {f: (probas[f], y[f], val["titre"].tolist()) for f in ("durée", "résiliation", "responsabilité")}
    dev, _ = charger_contractnli(CHEMIN_NLI, "dev")
    textes, etiq, groupes = [], [], []
    for d in dev:
        segments = segmenter(d.titre, d.texte, coupe_aux_lignes=True)
        textes += [s.texte for s in segments]
        etiq += [bool(c) for c in categories_par_segment(segments, annotations_confidentialite(d))]
        groupes += [d.titre] * len(segments)
    chemin = RACINE / "models" / "f2-confidentialite-legal-bert-small"
    appareil = choisir_appareil()
    conf = predire_probas(AutoModelForSequenceClassification.from_pretrained(chemin).to(appareil),
                          AutoTokenizer.from_pretrained(chemin), textes, appareil, 256)[:, 0]
    resultat["confidentialité"] = (conf, np.array(etiq), groupes)
    return resultat


def scores_nli() -> tuple[np.ndarray, np.ndarray, list[str]]:
    """Score max(s_E, s_C) et justesse de l'étiquette affirmée, pour les couples du dev où le NLI affirme."""
    dev, labels = charger_contractnli(CHEMIN_NLI, "dev")
    hypotheses = {h: v["hypothesis"] for h, v in sorted(labels.items())}
    couples = [(d, h) for d in dev for h in hypotheses]
    toutes, bornes = [], []
    for d, h in couples:
        p = paires_document(d, h, hypotheses[h])
        bornes.append((len(toutes), len(toutes) + len(p)))
        toutes.extend(p)
    dossier = RACINE / "models" / "f4-nli-legal-bert-small"
    appareil = choisir_appareil()
    probas = probas_paires(AutoModelForSequenceClassification.from_pretrained(dossier).to(appareil),
                           AutoTokenizer.from_pretrained(dossier), toutes, appareil, 128)
    s, y, g = [], [], []
    for (d, h), (a, b) in zip(couples, bornes):
        decision = decider(probas[a:b], SEUIL_DOCUMENT_NLI, 0.95)
        if decision.etiquette == "NotMentioned":
            continue
        s.append(decision.score)
        y.append(decision.etiquette == d.choix.get(h, "NotMentioned"))
        g.append(d.titre)
    return np.array(s), np.array(y), g


def main() -> None:
    """Mesure la calibration avant / après Platt, trace les diagrammes, enregistre les calibreurs adoptés."""
    donnees = {f"F2 {f}": v for f, v in scores_f2().items()}
    donnees["F4 NLI (document)"] = scores_nli()
    lignes, adoptes = [], {}
    figure, axes = plt.subplots(1, len(donnees), figsize=(4 * len(donnees), 4))
    for axe, (nom, (p, y, g)) in zip(axes, donnees.items()):
        y = y.astype(int)
        calibre = croiser(p, y, g)
        ligne = {"score": nom, "exemples": len(p), "positifs": int(y.sum()),
                 "ECE brut": ece(p, y), "ECE calibré (non vu)": ece(calibre, y),
                 "Brier brut": float(np.mean((p - y) ** 2)), "Brier calibré (non vu)": float(np.mean((calibre - y) ** 2))}
        ligne["adopté"] = ligne["ECE calibré (non vu)"] < ligne["ECE brut"]
        lignes.append(ligne)
        if ligne["adopté"]:
            modele = platt(p, y)
            adoptes[nom] = {"a": float(modele.coef_[0][0]), "b": float(modele.intercept_[0])}
        for scores, etiquette in ((p, "brut"), (calibre, "calibré (non vu)")):
            bords = np.linspace(0, 1, NB_INTERVALLES + 1)
            k = np.clip(np.digitize(scores, bords[1:-1]), 0, NB_INTERVALLES - 1)
            x = [scores[k == i].mean() for i in range(NB_INTERVALLES) if (k == i).any()]
            f = [y[k == i].mean() for i in range(NB_INTERVALLES) if (k == i).any()]
            axe.plot(x, f, marker="o", label=etiquette)
        axe.plot([0, 1], [0, 1], linestyle="--", color="grey", linewidth=0.8)
        axe.set_title(nom, fontsize=9)
        axe.set_xlabel("score moyen")
        axe.set_ylabel("fréquence observée")
        axe.legend(fontsize=7)
    figure.suptitle("Diagrammes de fiabilité (validation CUAD, dev ContractNLI)", fontsize=10)
    figure.tight_layout()
    chemin_figure = RACINE / "docs" / "analyses" / "calibration_validation.png"
    figure.savefig(chemin_figure, dpi=130)

    for l in lignes:
        print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in l.items()})
    (RACINE / "models" / "calibration.json").write_text(json.dumps(
        {"methode": "Platt sur logit (D-030)", "calibreurs": adoptes}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Calibreurs adoptés :", adoptes)

    mlflow.set_tracking_uri(f"sqlite:///{RACINE / 'mlflow.db'}")
    mlflow.set_experiment("calibration")
    with mlflow.start_run(run_name="platt-2plis-validation-dev"):
        mlflow.log_params({"methode": "Platt sur logit", "plis": "2 par contrat (graine 0)", "intervalles_ece": NB_INTERVALLES})
        for l in lignes:
            cle = "".join(c if c.isascii() and c.isalnum() else "_" for c in l["score"])
            mlflow.log_metrics({f"{cle}_ece_brut": l["ECE brut"], f"{cle}_ece_calibre": l["ECE calibré (non vu)"],
                                f"{cle}_brier_brut": l["Brier brut"], f"{cle}_brier_calibre": l["Brier calibré (non vu)"]})
        mlflow.log_artifact(str(chemin_figure))


if __name__ == "__main__":
    main()
