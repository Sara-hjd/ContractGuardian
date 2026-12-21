"""Script : courbes d'apprentissage des modèles Transformer, lues dans MLflow (éléments du rapport).

Place dans le projet : **lecture seule** des valeurs enregistrées pendant les entraînements (expériences
``F2-transformer`` et ``F4-nli``) ; rien n'est réentraîné ni recalculé. La base ``mlflow.db`` est ouverte
en mode lecture seule de SQLite, elle ne peut donc pas être modifiée.

Lancement, depuis la racine du projet, avec le .venv :

    .venv/bin/python evaluation/rapport_courbes.py

Sorties : ``docs/rapport/01_courbes_apprentissage.csv`` (commité) et ``docs/rapport/images/01_*.png`` (local).
"""

import csv
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # pas de fenêtre : le script écrit seulement des fichiers
import matplotlib.pyplot as plt

RACINE = Path(__file__).resolve().parents[1]
SORTIE = RACINE / "docs" / "rapport"
IMAGES = SORTIE / "images"

# Runs d'entraînement (identifiants MLflow) : modèle, jeu de validation et rôle dans le gel (D-031).
RUNS: dict[str, dict[str, str]] = {
    "46221b6d58cf48a0bd5660f247456f30": {"modele": "F2 CUAD, poids atténué (racine)", "fichier": "f2_cuad_poids_racine",
                                         "validation": "validation CUAD", "gel": "retenu (durée, responsabilité)"},
    "f10630170d6645e1bfd83f118e0606b0": {"modele": "F2 CUAD, poids = négatifs / positifs", "fichier": "f2_cuad_poids_rapport",
                                         "validation": "validation CUAD", "gel": "écarté"},
    "0e5cdf5ef0d54312a014c6fc9482ed59": {"modele": "F2 confidentialité", "fichier": "f2_confidentialite",
                                         "validation": "dev ContractNLI", "gel": "retenu"},
    "3a33b7d1b47046b8aac764012d55439b": {"modele": "F4 NLI (paires)", "fichier": "f4_nli",
                                         "validation": "dev ContractNLI", "gel": "retenu"},
}


def lire(connexion: sqlite3.Connection, run: str, cle: str) -> dict[int, float]:
    """Valeurs d'une métrique par étape (époque) pour un run.

    Args:
        connexion: Connexion en lecture seule à ``mlflow.db``.
        run: Identifiant du run.
        cle: Nom de la métrique.

    Returns:
        ``époque -> valeur`` (vide si la métrique n'a pas été enregistrée par époque).
    """
    lignes = connexion.execute("SELECT step, value FROM metrics WHERE run_uuid = ? AND key = ? AND step > 0 ORDER BY step",
                               (run, cle)).fetchall()
    return {int(s): float(v) for s, v in lignes}


def parametre(connexion: sqlite3.Connection, run: str, cle: str) -> str:
    """Valeur d'un paramètre du run, ou chaîne vide s'il est absent."""
    ligne = connexion.execute("SELECT value FROM params WHERE run_uuid = ? AND key = ?", (run, cle)).fetchone()
    return ligne[0] if ligne else ""


def main() -> None:
    """Écrit le CSV et une figure par modèle."""
    IMAGES.mkdir(parents=True, exist_ok=True)
    connexion = sqlite3.connect(f"file:{RACINE / 'mlflow.db'}?mode=ro", uri=True)
    lignes = []
    for run, info in RUNS.items():
        pertes = lire(connexion, run, "perte_entrainement")
        f1 = lire(connexion, run, "macro_f1_val_par_epoque")
        meilleure = parametre(connexion, run, "meilleure_epoque") or "non choisie (dernière époque gardée)"
        for e in sorted(pertes):
            lignes.append({"modele": info["modele"], "run_mlflow": run, "gel_D031": info["gel"], "epoque": e,
                           "perte_entrainement": round(pertes[e], 4),
                           "macro_f1_validation": round(f1[e], 4) if e in f1 else "non enregistré",
                           "jeu_validation": info["validation"], "meilleure_epoque": meilleure,
                           "epoques": parametre(connexion, run, "epoques"),
                           "taux_apprentissage": parametre(connexion, run, "taux_apprentissage"),
                           "taille_lot": parametre(connexion, run, "taille_lot"),
                           "longueur_max": parametre(connexion, run, "longueur_max")})
        fig, a = plt.subplots(figsize=(6.5, 4))
        x = sorted(pertes)
        a.plot(x, [pertes[e] for e in x], marker="o", color="#1f5fa8", label="perte d'entraînement")
        a.set_xlabel("époque")
        a.set_ylabel("perte d'entraînement", color="#1f5fa8")
        a.set_xticks(x)
        if f1:
            b = a.twinx()
            b.plot(sorted(f1), [f1[e] for e in sorted(f1)], marker="s", color="#c0392b", label=f"macro-F1 ({info['validation']})")
            b.set_ylabel(f"macro-F1 ({info['validation']})", color="#c0392b")
            b.set_ylim(0, 1)
            if meilleure.isdigit():
                b.axvline(int(meilleure), color="grey", linestyle="--", linewidth=1)
                b.annotate(f"meilleure époque : {meilleure}", (int(meilleure), 0.05), ha="right", fontsize=8, color="grey")
        else:
            a.annotate("métrique de validation par époque non enregistrée", (0.5, 0.92), xycoords="axes fraction",
                       ha="center", fontsize=8, color="grey")
        a.set_title(f"{info['modele']} — lu dans MLflow")
        fig.tight_layout()
        fig.savefig(IMAGES / f"01_{info['fichier']}.png", dpi=150)
        plt.close(fig)
    connexion.close()
    with open(SORTIE / "01_courbes_apprentissage.csv", "w", newline="", encoding="utf-8") as f:
        ecrivain = csv.DictWriter(f, fieldnames=list(lignes[0]))
        ecrivain.writeheader()
        ecrivain.writerows(lignes)
    for ligne in lignes:
        print(ligne)


if __name__ == "__main__":
    main()
