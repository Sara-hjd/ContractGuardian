"""Données du tableau de bord administrateur (D-036) : lecture seule de résultats déjà enregistrés.

Place dans le projet : le tableau de bord **affiche** ; il ne calcule aucun résultat de modèle et ne touche
jamais au jeu de test. Ses sources :

- qualité des modèles : ``data/processed/evaluation_finale_{val,test}.json`` (écrits une seule fois par
  ``evaluation/evaluation_finale.py``, D-033) et ``mlflow.db`` (courbes d'entraînement), ouverts en lecture ;
- registre du gel : ``cg.gel`` (seule la vérification des empreintes est refaite, à la demande) ;
- utilisation et traces : tables ``executions``, ``contrats``, ``revues``, ``decisions_revue`` — **métadonnées
  seulement** (jamais une question, un passage ou une citation : l'administrateur ne lit pas les contrats).
"""

import json
import sqlite3
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import psycopg

from cg import config, gel

RESULTATS: Path = config.RACINE / "data" / "processed"
MLFLOW: Path = config.RACINE / "mlflow.db"
MENTION_TEST = "Jeu de test évalué une seule fois, le 2026-11-30 (D-033) ; aucun réglage ensuite."
MENTION_USAGE = "Indicateurs d'usage, non scientifiques : ils décrivent l'utilisation de l'application, pas la qualité des modèles."
DEMARREE_LE = datetime.now(timezone.utc)
FAMILLES_CUAD = ("durée", "résiliation", "responsabilité")
METHODES = ("mots-clés", "BM25", "TF-IDF", "retenu (D-012)")
COURBES = {  # (expérience MLflow, exécution) -> modèle et rôle ; « retenu » = modèle figé par D-031
    ("F2-transformer", "cuad-legal-bert-small-poids-racine"): ("F2 durée et responsabilité", True),
    ("F2-transformer", "cuad-legal-bert-small"): ("F2 durée et responsabilité (essai sans poids)", False),
    ("F2-transformer", "confidentialite-legal-bert-small"): ("F2 confidentialité", True),
    ("F4-nli", "legal-bert-small-paires"): ("F4 NLI", True),
}
TYPES_QUESTIONS = ("question_extractif", "question_rag")


def _lire_json(nom: str) -> dict | None:
    chemin = RESULTATS / nom
    return json.loads(chemin.read_text(encoding="utf-8")) if chemin.exists() else None


def _indicateur(nom: str, fonction: str, mesure: str, val: dict | None, test: dict | None, cle: str,
                cle_ic: str | None = None) -> dict:
    """Une mesure pour les deux jeux (valeur et intervalle de confiance à 95 % s'il existe)."""
    def extraire(d: dict | None) -> tuple[float | None, list | None]:
        if d is None:
            return None, None
        return d.get(cle), d.get(cle_ic) if cle_ic else None
    v, vic = extraire(val)
    t, tic = extraire(test)
    return {"nom": nom, "fonction": fonction, "mesure": mesure, "validation": v, "validation_ic95": vic,
            "test": t, "test_ic95": tic}


def qualite() -> dict:
    """Résultats enregistrés : validation et test côte à côte, méthodes, calibration, courbes d'entraînement.

    Returns:
        Un dictionnaire prêt pour l'affichage ; ``disponible`` est faux si les fichiers de résultats manquent
        (ils ne sont pas versionnés : ``data/`` reste local, règle 5).
    """
    val, test = _lire_json("evaluation_finale_val.json"), _lire_json("evaluation_finale_test.json")
    if val is None or test is None:
        return {"disponible": False, "mention": MENTION_TEST,
                "message": "Résultats absents de data/processed/ (fichiers locaux non versionnés)."}

    def f2(d: dict, famille: str) -> dict:
        return d["f2"]["systemes"]["retenu (D-012)"][famille]

    def sous(d: dict, *chemin: str) -> dict:
        for c in chemin:
            d = d[c]
        return d

    indicateurs = [_indicateur(f"Clauses : {f}", "F2", "F1 par segment", f2(val, f), f2(test, f), "f1", "IC95_f1")
                   for f in FAMILLES_CUAD]
    indicateurs += [
        _indicateur("Clauses : confidentialité", "F2", "F1 par segment", sous(val, "contractnli", "confidentialite", "retenu (seuil 0,95)"),
                    sous(test, "contractnli", "confidentialite", "retenu (seuil 0,95)"), "f1", "IC95_f1"),
        _indicateur("Hypothèse (NLI)", "F4", "macro-F1", sous(val, "contractnli", "f4", "etiquettes"),
                    sous(test, "contractnli", "f4", "etiquettes"), "macro_f1", "IC95_macro_f1"),
        _indicateur("Questions : RAG + vérification NLI", "F5", "exactitude équilibrée",
                    sous(val, "f5", "reponses", "RAG + vérification NLI 0,85"),
                    sous(test, "f5", "reponses", "RAG + vérification NLI 0,85"), "exactitude equilibree",
                    "IC95_exactitude_equilibree"),
        _indicateur("Questions : extractif", "F5", "exactitude équilibrée", sous(val, "f5", "reponses", "extractif (seuil 0,71)"),
                    sous(test, "f5", "reponses", "extractif (seuil 0,71)"), "exactitude equilibree"),
        _indicateur("Recherche hybride (BM25 + embeddings)", "F5", "rappel@5", sous(val, "f5", "recherche", "hybride : BM25 + embeddings"),
                    sous(test, "f5", "recherche", "hybride : BM25 + embeddings"), "rappel@5"),
    ]
    methodes = {jeu: {m: {f: {k: d["f2"]["systemes"][m][f].get(k) for k in ("precision", "rappel_annotation", "f1")}
                          for f in (*FAMILLES_CUAD, "macro")} for m in METHODES}
                for jeu, d in (("validation", val), ("test", test))}
    calibration = [{"modele": nom, "validation": val["calibration"][nom], "test": test["calibration"][nom]}
                   for nom in val["calibration"]]
    return {"disponible": True, "mention": MENTION_TEST, "rapport": "docs/analyses/test_final.md",
            "genere_le": {"validation": val["genere_le"], "test": test["genere_le"]},
            "signature_test": test.get("signature"), "gel": test.get("gel"),
            "indicateurs": indicateurs, "methodes": methodes, "methodes_ordre": list(METHODES),
            "familles": list(FAMILLES_CUAD), "calibration": calibration, "courbes": courbes_mlflow()}


def courbes_mlflow(chemin: Path = MLFLOW) -> list[dict]:
    """Courbes d'entraînement par époque (perte, macro-F1 de validation), lues dans MLflow en lecture seule.

    Args:
        chemin: Base SQLite de MLflow.

    Returns:
        Une entrée par modèle : nom, retenu ou non, et les points ``{mesure: [[époque, valeur], …]}``.
    """
    if not chemin.exists():
        return []
    with sqlite3.connect(f"file:{chemin}?mode=ro", uri=True) as db:
        lignes = db.execute("""SELECT e.name, r.name, m.key, m.step, m.value FROM metrics m
                               JOIN runs r ON r.run_uuid = m.run_uuid JOIN experiments e ON e.experiment_id = r.experiment_id
                               WHERE m.key IN ('perte_entrainement', 'macro_f1_val_par_epoque') AND r.lifecycle_stage = 'active'
                               ORDER BY e.name, r.name, m.key, m.step""").fetchall()
    courbes: dict[tuple[str, str], dict] = {}
    for experience, execution, cle, etape, valeur in lignes:
        if (experience, execution) not in COURBES:
            continue
        nom, retenu = COURBES[(experience, execution)]
        c = courbes.setdefault((experience, execution), {"modele": nom, "experience": experience, "execution": execution,
                                                         "retenu": retenu, "points": {}})
        c["points"].setdefault(cle, []).append([etape, round(valeur, 4)])
    return list(courbes.values())


def registre_gel() -> dict:
    """Registre du gel D-031 et vérification **en direct** des empreintes des fichiers de ``models/``.

    Returns:
        Modèles (rôle, fichier, empreinte figée, état), seuils, paramètres du RAG, heure et durée de la vérification.
    """
    debut = time.perf_counter()
    etats = gel.verifier_modeles()
    modeles = [{"nom": n, "role": m["role"], "fichier": m["fichier"], "empreinte": m["empreinte"], "etat": etats[n]}
               for n, m in gel.MODELES.items()]
    return {"version": gel.VERSION_GEL, "modeles": modeles, "seuils": gel.SEUILS, "rag": gel.PARAMETRES_RAG,
            "llm_configure": config.LLM_MODELE, "conforme": all(e == "conforme" for e in etats.values()),
            "verifie_le": datetime.now(timezone.utc).isoformat(), "duree_s": round(time.perf_counter() - debut, 2)}


def utilisation(connexion: psycopg.Connection, jours: int = 30) -> dict:
    """Indicateurs d'usage (non scientifiques) : volumes, abstention, temps de réponse, retours des relecteurs.

    Args:
        connexion: Connexion à la base.
        jours: Fenêtre de l'activité par jour.

    Returns:
        Les compteurs et séries, avec la mention « indicateurs d'usage, non scientifiques ».
    """
    with connexion.cursor() as c:
        c.execute("SELECT count(*) FROM contrats WHERE source = 'import'")
        contrats = c.fetchone()[0]
        c.execute("SELECT type, count(*), avg(duree_s) FROM executions GROUP BY type")
        par_type = {t: {"nombre": n, "duree_moyenne_s": round(d, 2) if d is not None else None} for t, n, d in c.fetchall()}
        c.execute("""SELECT type, count(*) FILTER (WHERE (resultat->>'abstention')::boolean), count(*)
                     FROM executions WHERE type = ANY(%s) GROUP BY type""", (list(TYPES_QUESTIONS),))
        abstention = {t: {"abstentions": a, "questions": n, "taux": round(a / n, 3) if n else None} for t, a, n in c.fetchall()}
        c.execute("""SELECT cible, statut, count(*) FROM revues WHERE cible IN ('clause', 'alerte') GROUP BY 1, 2""")
        revues: dict[str, dict[str, int]] = {}
        for cible, statut, n in c.fetchall():
            revues.setdefault(cible, {"a_verifier": 0, "verifie": 0, "rejete": 0})[statut] = n
        c.execute("""SELECT d::date, count(*) FILTER (WHERE e.type = ANY(%s)), count(*) FILTER (WHERE e.type = 'export'),
                            count(*) FILTER (WHERE NOT e.type = ANY(%s) AND e.type <> 'export')
                     FROM generate_series(current_date - %s::int + 1, current_date, '1 day') d
                     LEFT JOIN executions e ON e.cree_le::date = d::date GROUP BY 1 ORDER BY 1""",
                  (list(TYPES_QUESTIONS), list(TYPES_QUESTIONS), jours))
        activite = [{"jour": d.isoformat(), "questions": q, "exports": x, "autres": a} for d, q, x, a in c.fetchall()]
        c.execute("""SELECT d::date, count(cc.id) FROM generate_series(current_date - %s::int + 1, current_date, '1 day') d
                     LEFT JOIN contrats cc ON cc.importe_le::date = d::date AND cc.source = 'import' GROUP BY 1 ORDER BY 1""",
                  (jours,))
        for ligne, (_, n) in zip(activite, c.fetchall()):
            ligne["imports"] = n
    questions = sum(par_type.get(t, {}).get("nombre", 0) for t in TYPES_QUESTIONS)
    total_abst = sum(v["abstentions"] for v in abstention.values())
    durees = [(v["nombre"], v["duree_moyenne_s"]) for t, v in par_type.items() if t in TYPES_QUESTIONS and v["duree_moyenne_s"]]
    decides = {cible: {**v, "decides": v["verifie"] + v["rejete"],
                       "part_validees": round(v["verifie"] / (v["verifie"] + v["rejete"]), 3) if v["verifie"] + v["rejete"] else None}
               for cible, v in revues.items()}
    return {"mention": MENTION_USAGE, "contrats_importes": contrats, "questions": questions,
            "exports": par_type.get("export", {}).get("nombre", 0),
            "taux_abstention": round(total_abst / questions, 3) if questions else None,
            "temps_reponse_moyen_s": round(sum(n * d for n, d in durees) / sum(n for n, _ in durees), 2) if durees else None,
            "par_type": par_type, "abstention_par_mode": abstention, "revues": decides, "activite": activite,
            "fenetre_jours": jours}


def traces(connexion: psycopg.Connection, limite: int = 50) -> dict:
    """Dernières traces et dernières décisions de revue : **métadonnées seulement**.

    Ni question, ni passage, ni citation, ni titre de contrat : seulement le numéro du contrat.

    Args:
        connexion: Connexion à la base.
        limite: Nombre de lignes de chaque liste.

    Returns:
        ``{executions: […], revues: […]}``.
    """
    with connexion.cursor() as c:
        c.execute("""SELECT e.id, e.cree_le, e.type, e.contrat_id, u.nom, u.role, e.duree_s,
                            CASE WHEN e.type = ANY(%s) THEN (e.resultat->>'abstention')::boolean END,
                            e.versions->>'gel'
                     FROM executions e LEFT JOIN utilisateurs u ON u.id = e.utilisateur_id
                     ORDER BY e.id DESC LIMIT %s""", (list(TYPES_QUESTIONS), limite))
        executions = [{"id": i, "quand": q.isoformat(), "type": t, "contrat_id": cid, "par": nom, "role": role,
                       "duree_s": d, "abstention": a, "gel": g} for i, q, t, cid, nom, role, d, a, g in c.fetchall()]
        c.execute("""SELECT d.quand, d.contrat_id, d.cible, d.ancien_statut, d.nouveau_statut, u.nom, u.role
                     FROM decisions_revue d JOIN utilisateurs u ON u.id = d.utilisateur_id ORDER BY d.id DESC LIMIT %s""",
                  (limite,))
        revues = [{"quand": q.isoformat(), "contrat_id": cid, "cible": ci, "ancien_statut": a, "nouveau_statut": n,
                   "par": nom, "role": role} for q, cid, ci, a, n, nom, role in c.fetchall()]
    return {"executions": executions, "revues": revues,
            "note": "Métadonnées seulement : l'administrateur ne voit ni les questions, ni les passages, ni les citations."}


def sante(connexion: psycopg.Connection) -> dict:
    """État de la base, de l'API et du modèle de langage local (Ollama).

    Args:
        connexion: Connexion à la base.

    Returns:
        Un état par composant : ``ok`` ou ``erreur`` avec un détail.
    """
    etat: dict[str, dict] = {}
    try:
        debut = time.perf_counter()
        with connexion.cursor() as c:
            c.execute("""SELECT current_setting('server_version'), pg_database_size(current_database()),
                                (SELECT extversion FROM pg_extension WHERE extname = 'vector'),
                                (SELECT count(*) FROM contrats WHERE source = 'import'), (SELECT count(*) FROM segments)""")
            version, taille, vecteur, contrats, segments = c.fetchone()
        etat["base"] = {"statut": "ok", "version": f"PostgreSQL {version}", "pgvector": vecteur,
                        "taille_mo": round(taille / 1e6, 1), "contrats_importes": contrats, "segments": segments,
                        "latence_ms": round((time.perf_counter() - debut) * 1000, 1)}
    except psycopg.Error as erreur:
        etat["base"] = {"statut": "erreur", "detail": str(erreur).splitlines()[0]}
    etat["api"] = {"statut": "ok", "version": "0.1.0", "demarree_le": DEMARREE_LE.isoformat(),
                   "en_service_depuis_s": int((datetime.now(timezone.utc) - DEMARREE_LE).total_seconds())}
    try:
        debut = time.perf_counter()
        with urllib.request.urlopen(f"{config.LLM_URL}/api/tags", timeout=2) as reponse:  # noqa: S310 (adresse locale)
            modeles = [m["name"] for m in json.load(reponse).get("models", [])]
        etat["ollama"] = {"statut": "ok" if config.LLM_MODELE in modeles else "erreur", "modele_configure": config.LLM_MODELE,
                          "modele_present": config.LLM_MODELE in modeles, "modeles": modeles,
                          "latence_ms": round((time.perf_counter() - debut) * 1000, 1)}
    except (OSError, ValueError) as erreur:
        etat["ollama"] = {"statut": "erreur", "modele_configure": config.LLM_MODELE, "detail": str(erreur)}
    return {"composants": etat, "verifie_le": datetime.now(timezone.utc).isoformat()}
