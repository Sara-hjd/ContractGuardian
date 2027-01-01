"""Script : longueur des clauses annotées de CUAD, par famille et par catégorie (EDA, cahier PFA-13).

Place dans le projet : analyse **descriptive** des données d'entraînement et de validation (PFA-13, section 03 :
« analyser longueur des clauses, fréquence par catégorie »). Aucun modèle n'est entraîné ni réglé. Le test n'est
**pas** lu : seules les annotations des contrats ``train`` et ``val`` (``data/splits/cuad_v1_splits.json``) sont
mesurées ; le script s'arrête si un contrat de test apparaît.

Mesures, pour chaque clause annotée des 9 catégories de nos 3 familles (la confidentialité n'est pas dans CUAD,
D-002) : longueur en **caractères** et en **tokens** du tokeniseur de Legal-BERT small (le modèle figé de F2, qui
lit au plus 256 tokens par segment, D-012) ; médiane, quartiles, maximum, part au-delà de 256 tokens.

Lancement, depuis la racine du projet :

    PYTHONPATH=src .venv/bin/python evaluation/rapport_longueur_clauses.py

Sorties : ``docs/rapport/09_longueur_clauses.csv`` (chiffres seulement, commité) et
``docs/rapport/images/09_longueur_clauses.png`` (local, ignoré par Git).
"""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # pas de fenêtre : le script écrit seulement des fichiers
import matplotlib.pyplot as plt
import numpy as np
from transformers import AutoTokenizer

from cg.datasets.cuad import FAMILLE_DE, FAMILLES, charger_cuad
from cg.datasets.splits import lire_splits

RACINE = Path(__file__).resolve().parents[1]
CHEMIN_CUAD = RACINE / "data" / "raw" / "cuad" / "CUAD_v1" / "CUAD_v1.json"
TOKENISEUR = RACINE / "models" / "f2-cuad-legal-bert-small-poids-racine"  # même tokeniseur que le modèle figé
SORTIE = RACINE / "docs" / "rapport"
LIMITE_TOKENS = 256  # longueur maximale lue par Legal-BERT dans F2 (D-012)


def resume(valeurs: list[int]) -> dict[str, float]:
    """Statistiques descriptives d'une liste de longueurs.

    Args:
        valeurs: Longueurs (caractères ou tokens).

    Returns:
        Effectif, minimum, premier quartile, médiane, troisième quartile, maximum et moyenne.
    """
    v = np.array(valeurs)
    return {"n": int(v.size), "min": int(v.min()), "q1": float(np.percentile(v, 25)), "mediane": float(np.median(v)),
            "q3": float(np.percentile(v, 75)), "max": int(v.max()), "moyenne": round(float(v.mean()), 1)}


def main() -> None:
    """Mesure les clauses de train + validation et écrit le CSV et la figure."""
    textes, annotations = charger_cuad(CHEMIN_CUAD)
    jeu_de = lire_splits(RACINE / "data" / "splits" / "cuad_v1_splits.json")
    gardees = [a for a in annotations if a.categorie in FAMILLE_DE and jeu_de.get(a.titre) in ("train", "val")]
    if any(jeu_de.get(a.titre) == "test" for a in gardees):
        raise SystemExit("Un contrat de test a été lu : arrêt (règle 2, D-033).")
    tokeniseur = AutoTokenizer.from_pretrained(TOKENISEUR)
    # Sans [CLS] ni [SEP] : on mesure la clause elle-même ; le modèle ajoute ces 2 jetons à chaque segment.
    mesures = [(a, a.fin - a.debut, len(tokeniseur(textes[a.titre][a.debut:a.fin], add_special_tokens=False)["input_ids"]))
               for a in gardees]

    lignes: list[dict] = []
    groupes = [("famille", f, [m for m in mesures if FAMILLE_DE[m[0].categorie] == f]) for f in FAMILLES]
    groupes += [("catégorie", c, [m for m in mesures if m[0].categorie == c]) for f in FAMILLES for c in FAMILLES[f]]
    groupes.append(("ensemble", "3 familles", mesures))
    for niveau, nom, groupe in groupes:
        caracteres, tokens = [m[1] for m in groupe], [m[2] for m in groupe]
        rc, rt = resume(caracteres), resume(tokens)
        lignes.append({"niveau": niveau, "nom": nom,
                       "famille": FAMILLE_DE.get(nom, nom if niveau == "famille" else ""),
                       "clauses": rc["n"], "contrats": len({m[0].titre for m in groupe}),
                       **{f"car_{k}": v for k, v in rc.items() if k != "n"},
                       **{f"tok_{k}": v for k, v in rt.items() if k != "n"},
                       f"part_tok_sup_{LIMITE_TOKENS}": round(float(np.mean(np.array(tokens) > LIMITE_TOKENS)), 4),
                       f"nb_tok_sup_{LIMITE_TOKENS}": int(np.sum(np.array(tokens) > LIMITE_TOKENS))})
    with open(SORTIE / "09_longueur_clauses.csv", "w", newline="", encoding="utf-8") as f:
        ecrivain = csv.DictWriter(f, fieldnames=list(lignes[0]))
        ecrivain.writeheader()
        ecrivain.writerows(lignes)

    (SORTIE / "images").mkdir(parents=True, exist_ok=True)
    fig, a = plt.subplots(figsize=(7.5, 4.2))
    donnees = [[m[2] for m in mesures if FAMILLE_DE[m[0].categorie] == f] for f in FAMILLES]
    a.boxplot(donnees, orientation="horizontal", tick_labels=list(FAMILLES), showfliers=True, flierprops={"markersize": 2})
    a.set_xscale("log")
    a.axvline(LIMITE_TOKENS, color="#c0392b", linestyle="--", linewidth=1)
    # Texte placé à gauche de la ligne pour qu'il reste dans le cadre du graphique.
    a.annotate(f"{LIMITE_TOKENS} tokens (limite du modèle)", (LIMITE_TOKENS * 0.95, 3.35), fontsize=8,
               color="#c0392b", ha="right")
    a.set_xlabel("longueur de la clause annotée (tokens Legal-BERT, échelle logarithmique)")
    a.set_title("Longueur des clauses CUAD par famille — train + validation")
    fig.tight_layout()
    fig.savefig(SORTIE / "images" / "09_longueur_clauses.png", dpi=150)
    plt.close(fig)
    for ligne in lignes:
        print(ligne)


if __name__ == "__main__":
    main()
