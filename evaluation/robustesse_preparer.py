"""Script : préparer le test de robustesse rédactionnelle de F5 (cahier PFA-13, section 05).

Place dans le projet : tire **30 questions de validation avec réponse** (une par catégorie CUAD, graine 0), que
Sara et Ilyas réécrivent chacune en **deux variantes** de même sens (synonymes ; ordre des mots). Les variantes
sont des questions écrites par des humains (règle du projet : jamais par un outil). Le test n'est pas lu.

Deux fichiers :
- ``data/processed/robustesse_originales.csv`` (**local**, jamais commité) : les questions d'origine, à lire
  pour écrire les variantes ;
- ``data/annotations/f5_robustesse/variantes_v1.csv`` (**commité**, exception D-003) : références et colonnes
  vides pour les variantes. Il n'est **jamais écrasé** s'il existe déjà (le travail des annotateurs est protégé).

Lancement (base démarrée) : ``PYTHONPATH=src .venv/bin/python evaluation/robustesse_preparer.py``
"""

import csv
import random
from pathlib import Path

from cg.datasets.splits import lire_splits
from cg.recherche.questions_cuad import questions
from cg.stockage.connexion import connecter

RACINE = Path(__file__).resolve().parents[1]
ORIGINALES = RACINE / "data" / "processed" / "robustesse_originales.csv"
VARIANTES = RACINE / "data" / "annotations" / "f5_robustesse" / "variantes_v1.csv"
NOMBRE = 30
GRAINE = 0
COLONNES_VARIANTES = ["id_question", "titre", "categorie", "variante_synonymes", "variante_ordre", "auteur", "date"]


def tirer(candidates: list[dict], nombre: int, graine: int) -> list[dict]:
    """Tire ``nombre`` questions de catégories toutes différentes, de façon reproductible.

    Args:
        candidates: Questions avec réponse (clés ``titre``, ``categorie``).
        nombre: Nombre de questions voulues.
        graine: Graine du tirage.

    Returns:
        Les questions tirées, triées par catégorie.

    Raises:
        SystemExit: S'il y a moins de ``nombre`` catégories avec réponse.
    """
    par_categorie: dict[str, list[dict]] = {}
    for q in sorted(candidates, key=lambda q: (q["categorie"], q["titre"])):
        par_categorie.setdefault(q["categorie"], []).append(q)
    if len(par_categorie) < nombre:
        raise SystemExit(f"Seulement {len(par_categorie)} catégories avec réponse, {nombre} demandées.")
    generateur = random.Random(graine)
    categories = sorted(generateur.sample(sorted(par_categorie), nombre))
    return [generateur.choice(par_categorie[c]) for c in categories]


def main() -> None:
    """Tire les 30 questions et écrit les deux fichiers."""
    jeu_de = lire_splits(RACINE / "data" / "splits" / "cuad_v1_splits.json")
    titres = sorted(t for t, j in jeu_de.items() if j == "val")
    with connecter() as connexion, connexion.cursor() as c:
        c.execute("SELECT titre, id FROM contrats WHERE source = 'cuad'")
        contrats = dict(c.fetchall())
    choisies = tirer([q for q in questions(contrats, titres) if q["avec_reponse"]], NOMBRE, GRAINE)
    if any(jeu_de[q["titre"]] != "val" for q in choisies):
        raise SystemExit("Une question hors validation a été tirée : arrêt (règle 2).")
    with open(ORIGINALES, "w", newline="", encoding="utf-8") as f:
        ecrivain = csv.writer(f)
        ecrivain.writerow(["id_question", "titre", "categorie", "originale"])
        for i, q in enumerate(choisies, start=1):
            ecrivain.writerow([f"R{i:02d}", q["titre"], q["categorie"], q["requete"]])
    print(f"{len(choisies)} questions d'origine → {ORIGINALES.relative_to(RACINE)} (local, non commité)")
    if VARIANTES.exists():
        print(f"{VARIANTES.relative_to(RACINE)} existe déjà : il n'est pas modifié.")
        return
    VARIANTES.parent.mkdir(parents=True, exist_ok=True)
    with open(VARIANTES, "w", newline="", encoding="utf-8") as f:
        ecrivain = csv.writer(f)
        ecrivain.writerow(COLONNES_VARIANTES)
        for i, q in enumerate(choisies, start=1):
            ecrivain.writerow([f"R{i:02d}", q["titre"], q["categorie"], "", "", "", ""])
    print(f"Modèle à remplir → {VARIANTES.relative_to(RACINE)}")


if __name__ == "__main__":
    main()
