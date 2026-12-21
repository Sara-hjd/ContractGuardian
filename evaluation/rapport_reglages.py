"""Script : récapitulatif des réglages déjà mesurés (segmentation, top-k, recherche, poids, abstention).

Place dans le projet : **rassemble** des chiffres déjà enregistrés, pour le rapport ; rien n'est
réentraîné ni réglé. Sources lues (toutes en lecture seule) :

- ``mlflow.db`` (mode lecture seule de SQLite) : comparaison de segmentation (expérience
  ``F2-extraction-segments-pdf``) et poids des positifs (expérience ``F2-transformer``) ;
- ``data/processed/evaluation_finale_val.json`` : rappel@k des cinq recherches (validation, D-033) ;
- ``data/processed/rag_reglage_train_hybride_bm25.jsonl`` : réponses déjà collectées sur les 200 questions
  de réglage du **train** (D-025) ; la courbe couverture / erreur est recalculée avec la fonction ``mesurer``
  du script de réglage, sans réécrire sa figure ni MLflow. Contrôle : la ligne du seuil 0,85 doit
  égaler les métriques du run MLflow de D-025.
- ``docs/decisions.md`` (D-008) : statistiques de segmentation, recopiées ci-dessous.

Lancement : ``PYTHONPATH=src:evaluation .venv/bin/python evaluation/rapport_reglages.py``

Sorties : ``docs/rapport/03_reglages.csv``, ``docs/rapport/03_seuil_abstention_train.csv`` (commités) et
``docs/rapport/images/03_*.png`` (locales).
"""

import csv
import json
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # pas de fenêtre : le script écrit seulement des fichiers
import matplotlib.pyplot as plt
from regler_seuil_abstention_rag import SEUILS, mesurer

RACINE = Path(__file__).resolve().parents[1]
SORTIE = RACINE / "docs" / "rapport"
IMAGES = SORTIE / "images"
RUN_ABSTENTION = "f6dd6e7d07a644ae9ced17e37e5b5d09"  # seuil-abstention-rag-train-hybride_bm25-critereA

# D-008 (docs/decisions.md) : mesures de evaluation/comparer_segmentation_pdf.py sur les 408 contrats
# de train + validation, recopiées telles quelles (le script n'enregistre pas de fichier de résultats).
SEGMENTATION_D008: list[tuple[str, str, str]] = [
    ("segments", "PDF « texte »", "44 996"), ("segments", "PDF « blocs » (retenu)", "96 244"),
    ("longueur médiane (caractères)", "PDF « texte »", "148"), ("longueur médiane (caractères)", "PDF « blocs » (retenu)", "83"),
    ("segments au plafond (≥ 1 400 caractères)", "PDF « texte »", "18,8 %"),
    ("segments au plafond (≥ 1 400 caractères)", "PDF « blocs » (retenu)", "2,0 %"),
    ("annotations entières dans un seul segment", "PDF « texte »", "89,1 %"),
    ("annotations entières dans un seul segment", "PDF « blocs » (retenu)", "92,0 %"),
]


def metrique(connexion: sqlite3.Connection, nom_run: str, cle: str) -> float:
    """Valeur finale (étape 0) d'une métrique d'un run MLflow, désigné par son nom.

    Args:
        connexion: Connexion en lecture seule.
        nom_run: Nom du run (unique dans les expériences lues ici).
        cle: Nom de la métrique.

    Returns:
        La valeur enregistrée.
    """
    return float(connexion.execute(
        "SELECT m.value FROM metrics m JOIN runs r ON r.run_uuid = m.run_uuid WHERE r.name = ? AND m.key = ? AND m.step = 0",
        (nom_run, cle)).fetchone()[0])


def main() -> None:
    """Écrit le tableau récapitulatif, la courbe d'abstention et la figure du top-k."""
    IMAGES.mkdir(parents=True, exist_ok=True)
    lignes: list[dict] = []

    def ajouter(reglage: str, variante: str, mesure: str, valeur, jeu: str, source: str) -> None:
        lignes.append({"reglage": reglage, "variante": variante, "mesure": mesure,
                       "valeur": round(valeur, 4) if isinstance(valeur, float) else valeur, "jeu": jeu, "source": source})

    # 1. Segmentation (D-008 puis fusion des fragments, D-008 option 3).
    for mesure, variante, valeur in SEGMENTATION_D008:
        ajouter("segmentation des PDF", variante, mesure, valeur, "train + validation (408 contrats)",
                "docs/decisions.md D-008 (evaluation/comparer_segmentation_pdf.py)")
    connexion = sqlite3.connect(f"file:{RACINE / 'mlflow.db'}?mode=ro", uri=True)
    for run, variante in (("cuad->pdf", "TF-IDF appris sur texte CUAD, évalué sur blocs PDF"), ("pdf-fusion0", "blocs, sans fusion (retenu)"),
                          ("pdf-fusion20", "fusion < 20 caractères"), ("pdf-fusion40", "fusion < 40 caractères"),
                          ("pdf-fusion80", "fusion < 80 caractères")):
        for cle, nom in (("val_macro_f1", "macro-F1 par segment"), ("val_macro_rappel_annotation", "macro rappel par annotation")):
            ajouter("fusion des fragments (baseline TF-IDF)", variante, nom, metrique(connexion, run, cle), "validation CUAD",
                    f"MLflow F2-extraction-segments-pdf / {run} ; docs/analyses/baseline_segments_pdf_val.md")

    # 2. Poids des positifs du Transformer F2 (D-012).
    for run, variante in (("cuad-legal-bert-small", "poids = négatifs / positifs (≈ 100)"),
                          ("cuad-legal-bert-small-seuils-elargis", "≈ 100, grille de seuils élargie"),
                          ("cuad-legal-bert-small-poids-racine", "poids = racine du rapport (≈ 10, retenu)")):
        for cle, nom in (("val_duree_f1", "F1 durée"), ("val_resiliation_f1", "F1 résiliation"), ("val_responsabilite_f1", "F1 responsabilité"),
                         ("val_macro_f1", "macro-F1 par segment"), ("val_macro_rappel_annotation", "macro rappel par annotation")):
            ajouter("poids des positifs (Transformer F2)", variante, nom, metrique(connexion, run, cle), "validation CUAD",
                    f"MLflow F2-transformer / {run} ; docs/analyses/transformer_f2_val.md")

    # 3. Méthode de recherche et top-k (validation, évaluation finale de contrôle).
    recherche = json.loads((RACINE / "data" / "processed" / "evaluation_finale_val.json").read_text(encoding="utf-8"))["f5"]["recherche"]
    for methode, m in recherche.items():
        for k, v in m.items():
            ajouter("recherche (méthode et top-k)", methode, k, float(v), "validation CUAD (809 questions avec réponse)",
                    "data/processed/evaluation_finale_val.json f5.recherche ; docs/analyses/recherche_bm25_val.md")
    fig, a = plt.subplots(figsize=(6.5, 4.2))
    for methode, m in recherche.items():
        a.plot([1, 3, 5, 10], [m[f"rappel@{k}"] for k in (1, 3, 5, 10)], marker="o", label=methode)
    a.axvline(5, color="grey", linestyle="--", linewidth=1)
    a.annotate("5 passages donnés au LLM", (5.1, 0.22), fontsize=8, color="grey")
    a.set_xticks([1, 3, 5, 10])
    a.set_xlabel("k (nombre de passages retrouvés)")
    a.set_ylabel("rappel@k")
    a.set_ylim(0.15, 0.75)
    a.set_title("Recherche : rappel@k sur la validation (809 questions)")
    a.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(IMAGES / "03_rappel_at_k.png", dpi=150)
    plt.close(fig)

    # 4. Seuil d'abstention du RAG (D-025, 200 questions de réglage du train).
    reponses = [json.loads(l) for l in (RACINE / "data" / "processed" / "rag_reglage_train_hybride_bm25.jsonl")
                .read_text(encoding="utf-8").splitlines()]
    if len(reponses) != 200:
        raise SystemExit(f"collecte incomplète : {len(reponses)} questions sur 200")
    courbe = [{"seuil_nli": "sans NLI" if s is None else s, **{k: round(v, 4) for k, v in mesurer(reponses, s).items()}} for s in SEUILS]
    choisi = next(c for c in courbe if c["seuil_nli"] == 0.85)
    for cle_csv, cle_mlflow in (("couverture", "couverture"), ("erreur", "erreur"), ("exactitude equilibree", "exactitude_equilibree")):
        enregistre = float(connexion.execute("SELECT value FROM metrics WHERE run_uuid = ? AND key = ?",
                                             (RUN_ABSTENTION, cle_mlflow)).fetchone()[0])
        if abs(choisi[cle_csv] - round(enregistre, 4)) > 1e-4:
            raise SystemExit(f"Contrôle échoué ({cle_csv}) : {choisi[cle_csv]} au lieu de {enregistre:.4f}")
    connexion.close()
    with open(SORTIE / "03_seuil_abstention_train.csv", "w", newline="", encoding="utf-8") as f:
        ecrivain = csv.DictWriter(f, fieldnames=list(courbe[0]))
        ecrivain.writeheader()
        ecrivain.writerows(courbe)
    for c in courbe:
        if c["seuil_nli"] in ("sans NLI", 0.5, 0.85):
            nom = {"sans NLI": "sans NLI", 0.5: "seuil 0,5 (D-017, avant réglage)", 0.85: "seuil 0,85 (retenu, critère A)"}[c["seuil_nli"]]
            for k in ("couverture", "erreur", "exactitude equilibree"):
                ajouter("seuil d'abstention du RAG (NLI)", nom, k, c[k], "train (200 questions de réglage, graine 0)",
                        "data/processed/rag_reglage_train_hybride_bm25.jsonl recalculé ; MLflow seuil-abstention-rag-train-hybride_bm25-critereA ; D-025")
    with open(SORTIE / "03_reglages.csv", "w", newline="", encoding="utf-8") as f:
        ecrivain = csv.DictWriter(f, fieldnames=list(lignes[0]))
        ecrivain.writeheader()
        ecrivain.writerows(lignes)

    points = [c for c in courbe if c["seuil_nli"] != "sans NLI"]
    fig, a = plt.subplots(figsize=(6.5, 4.5))
    a.plot([c["couverture"] for c in points], [c["erreur"] for c in points], marker="o", color="#1f5fa8")
    for c in points[1::2]:
        a.annotate(f"{c['seuil_nli']:.2f}", (c["couverture"], c["erreur"]), fontsize=7, xytext=(3, 3), textcoords="offset points")
    sans = courbe[0]
    a.scatter([sans["couverture"]], [sans["erreur"]], marker="x", color="grey", label="sans NLI")
    a.scatter([choisi["couverture"]], [choisi["erreur"]], s=120, facecolors="none", edgecolors="#c0392b", label="0,85 (retenu, D-025)")
    a.set_xlabel("couverture (réponses données / questions)")
    a.set_ylabel("erreur (réponses fausses / réponses données)")
    a.set_title("Seuil d'abstention du RAG — 200 questions de réglage (train)")
    a.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(IMAGES / "03_courbe_abstention_train.png", dpi=150)
    plt.close(fig)
    print(f"{len(lignes)} lignes ; courbe :")
    for c in courbe:
        print(c)


if __name__ == "__main__":
    main()
