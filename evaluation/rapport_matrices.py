"""Script : matrices de confusion et PR-AUC de F2 et F4 sur la validation (éléments du rapport).

Place dans le projet : calcul **descriptif fait après coup** (D-037) pour le rapport, avec les modèles et
les seuils figés (D-031). Il ne lit **que** la validation CUAD et le dev ContractNLI : le test n'est jamais
ouvert (règle 2, D-033). Il n'écrit ni dans ``data/processed/``, ni dans MLflow, ni dans ``models/``.

Lancement, depuis la racine du projet, avec le .venv :

    PYTHONPATH=src:evaluation .venv/bin/python -u evaluation/rapport_matrices.py

Contrôle : la précision, le rappel et le F1 recalculés au seuil figé doivent être égaux (à 1e-4 près) à ceux
déjà enregistrés dans ``data/processed/evaluation_finale_val.json`` ; sinon le script s'arrête.

Sorties : ``docs/rapport/02_matrices_confusion.csv``, ``docs/rapport/02_f4_confusion_dev.csv`` (commitées,
chiffres seulement) et ``docs/rapport/images/02_*.png`` (locales, ignorées par Git).
"""

import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # pas de fenêtre : le script écrit seulement des fichiers
import matplotlib.pyplot as plt
import numpy as np
from evaluation_finale import CHEMIN_NLI, SEGMENTS_TRAIN_VAL
from sklearn.metrics import average_precision_score, confusion_matrix, precision_recall_curve

from cg import gel
from cg.datasets.contractnli import annotations_confidentialite, charger_contractnli
from cg.datasets.cuad import FAMILLES, categories_par_segment
from cg.datasets.segments import charger_segments, etiquettes
from cg.extraction.metriques import metriques_binaires
from cg.extraction.pipeline import SEUILS, ExtracteurClauses
from cg.extraction.transformer import choisir_appareil, predire_probas
from cg.ingestion.segmentation import segmenter
from cg.nli.paires import ETIQUETTES

RACINE = Path(__file__).resolve().parents[1]
SORTIE = RACINE / "docs" / "rapport"
IMAGES = SORTIE / "images"
ENREGISTRE = RACINE / "data" / "processed" / "evaluation_finale_val.json"


def controler(nom: str, mesure: dict[str, float], attendu: dict[str, float]) -> None:
    """Arrête le script si le recalcul diffère des chiffres déjà enregistrés.

    Args:
        nom: Ce qui est contrôlé (pour le message).
        mesure: Précision, rappel et F1 recalculés.
        attendu: Les mêmes, lus dans ``evaluation_finale_val.json``.

    Raises:
        SystemExit: Si une valeur diffère de plus de 1e-4.
    """
    for k in ("precision", "rappel", "f1"):
        if abs(round(mesure[k], 4) - attendu[k]) > 1e-4:
            raise SystemExit(f"Contrôle échoué pour {nom} ({k}) : {mesure[k]:.4f} au lieu de {attendu[k]}")


def ligne_binaire(tache: str, famille: str, jeu: str, y: np.ndarray, probas: np.ndarray, seuil: float) -> dict:
    """Matrice de confusion, PR-AUC et métriques d'une famille au seuil figé.

    Args:
        tache: ``F2`` (pour le fichier).
        famille: Famille de clauses.
        jeu: Nom du jeu évalué.
        y: Étiquettes vraies (booléens).
        probas: Probabilités du modèle retenu.
        seuil: Seuil figé (D-031).

    Returns:
        Une ligne du fichier CSV.
    """
    pred = probas >= seuil
    vn, fp, fn, vp = confusion_matrix(y, pred, labels=[False, True]).ravel()
    m = metriques_binaires(y, pred)
    return {"tache": tache, "famille": famille, "jeu": jeu, "segments": len(y), "positifs": int(y.sum()),
            "seuil_fige": seuil, "VP": int(vp), "FP": int(fp), "FN": int(fn), "VN": int(vn),
            "precision": round(m["precision"], 4), "rappel": round(m["rappel"], 4), "f1": round(m["f1"], 4),
            "pr_auc": round(float(average_precision_score(y, probas)), 4),
            "pr_auc_hasard": round(float(y.mean()), 4)}


def scores_confidentialite_dev() -> tuple[np.ndarray, np.ndarray]:
    """Segments du dev ContractNLI, étiquettes et probabilités du modèle de confidentialité.

    Même découpage que ``evaluation_finale.evaluer_contractnli`` (segments coupés aux lignes).

    Returns:
        (étiquettes vraies, probabilités).
    """
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    documents, _ = charger_contractnli(CHEMIN_NLI, "dev")
    textes, y = [], []
    for d in documents:
        segments = segmenter(d.titre, d.texte, coupe_aux_lignes=True)
        textes += [s.texte for s in segments]
        y += [bool(c) for c in categories_par_segment(segments, annotations_confidentialite(d))]
    chemin = RACINE / "models" / "f2-confidentialite-legal-bert-small"
    appareil = choisir_appareil()
    probas = predire_probas(AutoModelForSequenceClassification.from_pretrained(chemin).to(appareil),
                            AutoTokenizer.from_pretrained(chemin), textes, appareil, 256)[:, 0]
    return np.array(y), probas


def decisions_f4_dev() -> tuple[list[str], list[str]]:
    """Étiquettes vraies et décisions du NLI (F4) sur les couples (document, hypothèse) du dev.

    Même protocole que ``evaluation_finale.evaluer_contractnli`` (paires, seuils figés 0,85 et 0,95).

    Returns:
        (étiquettes vraies, étiquettes prédites).
    """
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    from cg.nli.modele import decider, probas_paires
    from cg.nli.paires import paires_document
    documents, labels = charger_contractnli(CHEMIN_NLI, "dev")
    hypotheses = {h: v["hypothesis"] for h, v in sorted(labels.items())}
    couples = [(d, h) for d in documents for h in hypotheses]
    toutes, bornes = [], []
    for d, h in couples:
        p = paires_document(d, h, hypotheses[h])
        bornes.append((len(toutes), len(toutes) + len(p)))
        toutes.extend(p)
    dossier = RACINE / "models" / "f4-nli-legal-bert-small"
    appareil = choisir_appareil()
    probas = probas_paires(AutoModelForSequenceClassification.from_pretrained(dossier).to(appareil),
                           AutoTokenizer.from_pretrained(dossier), toutes, appareil, 128)
    predites = [decider(probas[a:b], gel.SEUILS["F4 seuil document"], gel.SEUILS["F4 seuil évidence"]).etiquette
                for a, b in bornes]
    return [d.choix.get(h, "NotMentioned") for d, h in couples], predites


def dessiner_binaires(courbes: dict[str, tuple[np.ndarray, np.ndarray, float]], lignes: list[dict]) -> None:
    """Une figure par famille : matrice de confusion (gauche) et courbe précision-rappel (droite).

    Args:
        courbes: ``famille -> (y, probas, seuil)``.
        lignes: Lignes du CSV (même ordre que ``courbes``).
    """
    for (famille, (y, probas, seuil)), ligne in zip(courbes.items(), lignes):
        fig, (a, b) = plt.subplots(1, 2, figsize=(10, 4.2))
        mat = np.array([[ligne["VN"], ligne["FP"]], [ligne["FN"], ligne["VP"]]])
        a.imshow(mat, cmap="Blues")
        for (i, j), v in np.ndenumerate(mat):
            a.text(j, i, f"{v:,}".replace(",", " "), ha="center", va="center",
                   color="white" if v > mat.max() / 2 else "black", fontsize=12)
        a.set_xticks([0, 1], ["prédit non", "prédit oui"])
        a.set_yticks([0, 1], ["vrai non", "vrai oui"])
        a.set_title(f"Matrice de confusion (seuil figé {seuil})")
        precision, rappel, _ = precision_recall_curve(y, probas)
        b.plot(rappel, precision, color="#1f5fa8")
        b.scatter([ligne["rappel"]], [ligne["precision"]], color="#c0392b", zorder=3, label=f"seuil figé {seuil}")
        b.axhline(ligne["pr_auc_hasard"], color="grey", linestyle="--", linewidth=1, label="hasard (taux de positifs)")
        b.set_xlabel("rappel")
        b.set_ylabel("précision")
        b.set_xlim(0, 1)
        b.set_ylim(0, 1.02)
        b.set_title(f"Courbe précision-rappel (PR-AUC = {ligne['pr_auc']:.3f})")
        b.legend(loc="lower left", fontsize=8)
        fig.suptitle(f"F2 {famille} — {ligne['jeu']} (calcul descriptif après coup, D-037)")
        fig.tight_layout()
        fig.savefig(IMAGES / f"02_f2_{famille}.png", dpi=150)
        plt.close(fig)


def dessiner_f4(mat: np.ndarray) -> None:
    """Matrice de confusion 3 × 3 du NLI sur le dev (lignes : vrai ; colonnes : prédit).

    Args:
        mat: Matrice dans l'ordre de ``ETIQUETTES``.
    """
    fig, a = plt.subplots(figsize=(6, 5))
    a.imshow(mat, cmap="Blues")
    for (i, j), v in np.ndenumerate(mat):
        a.text(j, i, str(v), ha="center", va="center", color="white" if v > mat.max() / 2 else "black", fontsize=12)
    a.set_xticks(range(len(ETIQUETTES)), [f"prédit\n{e}" for e in ETIQUETTES])
    a.set_yticks(range(len(ETIQUETTES)), [f"vrai {e}" for e in ETIQUETTES])
    a.set_title("F4 NLI — dev ContractNLI (seuils figés 0,85 / 0,95)")
    fig.tight_layout()
    fig.savefig(IMAGES / "02_f4_dev.png", dpi=150)
    plt.close(fig)


def main() -> None:
    """Calcule et écrit les matrices et PR-AUC (validation et dev seulement)."""
    etat = gel.verifier_modeles()
    if any(v != "conforme" for v in etat.values()):
        raise SystemExit(f"Modèles non conformes au gel (D-031) : {etat}")
    IMAGES.mkdir(parents=True, exist_ok=True)
    enregistre = json.loads(ENREGISTRE.read_text(encoding="utf-8"))
    lignes, courbes = [], {}

    print("F2 CUAD (validation)…", flush=True)
    df = charger_segments(SEGMENTS_TRAIN_VAL, {"val"}).reset_index(drop=True)
    y = etiquettes(df)
    probas = ExtracteurClauses().probabilites(df["texte"].tolist())
    for f in FAMILLES:
        ligne = ligne_binaire("F2", f, "validation CUAD", y[f], probas[f], SEUILS[f])
        controler(f"F2 {f}", ligne, enregistre["f2"]["systemes"]["retenu (D-012)"][f])
        lignes.append(ligne)
        courbes[f] = (y[f], probas[f], SEUILS[f])

    print("F2 confidentialité (dev ContractNLI)…", flush=True)
    y_c, p_c = scores_confidentialite_dev()
    ligne = ligne_binaire("F2", "confidentialité", "dev ContractNLI", y_c, p_c, SEUILS["confidentialité"])
    controler("F2 confidentialité", ligne, enregistre["contractnli"]["confidentialite"]["retenu (seuil 0,95)"])
    lignes.append(ligne)
    courbes["confidentialité"] = (y_c, p_c, SEUILS["confidentialité"])

    with open(SORTIE / "02_matrices_confusion.csv", "w", newline="", encoding="utf-8") as f:
        ecrivain = csv.DictWriter(f, fieldnames=list(lignes[0]))
        ecrivain.writeheader()
        ecrivain.writerows(lignes)
    dessiner_binaires(courbes, lignes)

    print("F4 NLI (dev ContractNLI)…", flush=True)
    vraies, predites = decisions_f4_dev()
    from cg.nli.evaluation import metriques_etiquettes
    m = metriques_etiquettes(vraies, predites)
    attendu = enregistre["contractnli"]["f4"]["etiquettes"]
    if abs(round(m["macro_f1"], 4) - attendu["macro_f1"]) > 1e-4:
        raise SystemExit(f"Contrôle F4 échoué : macro-F1 {m['macro_f1']:.4f} au lieu de {attendu['macro_f1']}")
    mat = confusion_matrix(vraies, predites, labels=list(ETIQUETTES))
    with open(SORTIE / "02_f4_confusion_dev.csv", "w", newline="", encoding="utf-8") as f:
        ecrivain = csv.writer(f)
        ecrivain.writerow(["vrai \\ prédit", *ETIQUETTES, "total"])
        for e, rang in zip(ETIQUETTES, mat):
            ecrivain.writerow([e, *map(int, rang), int(rang.sum())])
    dessiner_f4(mat)
    print(json.dumps(lignes, ensure_ascii=False, indent=1))
    print("F4 dev :", ETIQUETTES, mat.tolist(), "macro-F1", round(m["macro_f1"], 4))


if __name__ == "__main__":
    main()
