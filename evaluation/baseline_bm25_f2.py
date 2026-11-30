"""Script : baseline BM25 pour F2, comparée aux mots-clés, sur la VALIDATION (D-029).

Lancement, depuis la racine du projet, avec le .venv et la base démarrée (pour la racinisation) :

    PYTHONPATH=src .venv/bin/python -u evaluation/baseline_bm25_f2.py

Méthode (écrite dans D-029 avant le calcul) :
- pour chaque catégorie CUAD d'une famille, requête « catégorie. description » (comme F5) ; score
  d'un segment pour la famille = maximum des scores BM25 de ses catégories ; BM25 sur les segments du
  **même contrat** (k1 = 1,2, b = 0,75 ; mots = lexèmes PostgreSQL, comme ``cg.recherche.bm25``) ;
- seuil choisi sur la validation avec le critère de D-012 : rappel par annotation maximal sous
  précision par segment ≥ 0,50 ; seuils essayés = quantiles des scores, par pas de 0,5 %.
La baseline mots-clés (sans seuil) est recalculée ici. Le test n'est pas ouvert.
"""

import json
from collections import Counter
from pathlib import Path

import mlflow
import numpy as np
import pandas as pd
from critere_selection_f2_equitable import CHEMIN, DOSSIER_CUAD, PRECISION_MIN, segments_par_annotation

from cg.datasets.cuad import FAMILLES
from cg.datasets.segments import charger_segments, etiquettes
from cg.extraction.metriques import metriques_binaires
from cg.extraction.mots_cles import predire_mots_cles
from cg.recherche.bm25 import IndexBM25
from cg.recherche.questions_cuad import requete
from cg.stockage.connexion import connecter

RACINE = Path(__file__).resolve().parents[1]
QUANTILES = np.round(np.arange(0.0, 0.9951, 0.005), 3)


def requetes_par_famille() -> dict[str, list[str]]:
    """Requêtes « catégorie. description » de CUAD, pour chaque famille (aucune étiquette utilisée)."""
    with open(DOSSIER_CUAD / "CUAD_v1.json", encoding="utf-8") as f:
        qas = json.load(f)["data"][0]["paragraphs"][0]["qas"]
    par_categorie = {qa["id"].rsplit("__", 1)[1]: requete(qa["question"]) for qa in qas}
    return {fam: [par_categorie[c] for c in cats] for fam, cats in FAMILLES.items()}


def lexemes(textes: list[str]) -> list[Counter]:
    """Lexèmes PostgreSQL (``to_tsvector('english', …)``) de chaque texte, avec leur nombre d'occurrences."""
    resultat: list[Counter] = []
    with connecter() as connexion, connexion.cursor() as c:
        for debut in range(0, len(textes), 2000):
            lot = textes[debut:debut + 2000]
            c.execute("""SELECT i, u.lexeme, cardinality(u.positions)
                         FROM unnest(%s::text[]) WITH ORDINALITY AS t(texte, i), unnest(to_tsvector('english', t.texte)) u""",
                      (lot,))
            compteurs = [Counter() for _ in lot]
            for i, mot, n in c.fetchall():
                compteurs[int(i) - 1][mot] = max(int(n or 0), 1)
            resultat.extend(compteurs)
    return resultat


def scores_bm25(val: pd.DataFrame, requetes: dict[str, list[str]]) -> dict[str, np.ndarray]:
    """Score BM25 de chaque segment pour chaque famille (index BM25 par contrat)."""
    freq = lexemes(val["texte"].tolist())
    mots_requetes = {fam: [sorted(c) for c in lexemes(qs)] for fam, qs in requetes.items()}
    scores = {fam: np.zeros(len(val)) for fam in FAMILLES}
    positions = {i: k for k, i in enumerate(val.index)}
    for _, groupe in val.groupby("titre"):
        index = IndexBM25.construire({i: freq[positions[i]] for i in groupe.index})
        for fam, liste in mots_requetes.items():
            for i in groupe.index:
                scores[fam][positions[i]] = max(index.score(m, i) for m in liste)
    return scores


def main() -> None:
    """BM25 et mots-clés sous le critère de D-012, famille par famille, sur la validation."""
    val = charger_segments(CHEMIN, {"val"}).reset_index(drop=True)
    y_val = etiquettes(val)
    annotations = segments_par_annotation(val)
    scores = scores_bm25(val, requetes_par_famille())
    mots_cles = predire_mots_cles(val["texte"].tolist())

    def mesurer(pred: np.ndarray, famille: str) -> dict:
        m = metriques_binaires(y_val[famille], pred)
        rappel_annot = float(np.mean([pred[idx].any() if idx else False for idx in annotations[famille]]))
        return {"rappel par annotation": rappel_annot, "précision": m["precision"], "rappel (segments)": m["rappel"],
                "F1 (segments)": m["f1"]}

    lignes = []
    for famille in FAMILLES:
        lignes.append({"famille": famille, "modèle": "Mots-clés", "seuil": None, **mesurer(mots_cles[famille], famille)})
        s = scores[famille]
        meilleur = None
        for seuil in np.unique(np.quantile(s[s > 0], QUANTILES)):
            pred = s >= seuil
            m = mesurer(pred, famille)
            if m["précision"] < PRECISION_MIN:
                continue
            if meilleur is None or m["rappel par annotation"] > meilleur["rappel par annotation"]:
                meilleur = {"famille": famille, "modèle": "BM25", "seuil": round(float(seuil), 3), **m}
        lignes.append(meilleur or {"famille": famille, "modèle": "BM25", "seuil": None,
                                   "rappel par annotation": None, "note": "aucun seuil n'atteint la précision 0,50"})
    tableau = pd.DataFrame(lignes)
    pd.set_option("display.width", 220)
    print(tableau.round(3).to_string(index=False))
    print("\nMoyenne (macro) du rappel par annotation :")
    print(tableau.groupby("modèle")["rappel par annotation"].mean().round(3).to_string())

    mlflow.set_tracking_uri(f"sqlite:///{RACINE / 'mlflow.db'}")
    mlflow.set_experiment("F2-extraction")
    with mlflow.start_run(run_name="baseline-bm25-validation-critere-D012"):
        mlflow.log_params({"k1": 1.2, "b": 0.75, "requetes": "catégorie. description (CUAD)",
                           "critere": "rappel par annotation, précision ≥ 0,50 (D-012)"})
        for l in lignes:
            if l["modèle"] == "BM25" and l.get("rappel par annotation") is not None:
                nom = l["famille"].encode("ascii", "ignore").decode()
                mlflow.log_metrics({f"{nom}_rappel_annotation": l["rappel par annotation"],
                                    f"{nom}_precision": l["précision"], f"{nom}_seuil": l["seuil"]})


if __name__ == "__main__":
    main()
