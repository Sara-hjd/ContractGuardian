"""Script : test de robustesse rédactionnelle de F5 sur la validation (cahier PFA-13, section 05).

Place dans le projet : calcul **descriptif fait après coup** (D-037), avec les modèles, seuils et réglages du RAG
**figés** (D-031) ; il ne sert à **aucun réglage**. Seule la **validation** est lue ; le script s'arrête si une
question porte sur un autre jeu, ou si un modèle n'est pas conforme au gel.

Pour chacune des 30 questions (``data/annotations/f5_robustesse/variantes_v1.csv``, variantes écrites par Sara
et Ilyas), trois formulations sont posées au même contrat : l'**originale** (requête CUAD), la variante
**synonymes** et la variante **ordre des mots**. Mesures :
- **recherche** (hybride BM25 + embeddings, D-024) : rang du premier bon segment, rappel@1, **rappel@5**, MRR ;
- **RAG** (5 passages, ``qwen3-vl:8b-instruct``, vérification NLI 0,85) : **taux d'abstention** et bonnes réponses
  (réponse citant un segment annoté) ;
- **stabilité** : part des questions dont le résultat (trouvé dans les 5 premiers ; abstention) est le même pour
  l'originale et la variante.

Lancement (base et Ollama démarrés) : ``PYTHONPATH=src:evaluation .venv/bin/python -u evaluation/rapport_robustesse.py``

Sorties (chiffres et identifiants seulement, aucun texte) : ``docs/rapport/10_robustesse.csv`` (une ligne par
formulation) et ``docs/rapport/10_robustesse_resume.csv`` (une ligne par formulation, agrégée).
"""

import csv
import time
from datetime import date
from pathlib import Path

import numpy as np

from cg import gel
from cg.datasets.splits import lire_splits
from cg.recherche.questions_cuad import questions
from cg.stockage.connexion import connecter

RACINE = Path(__file__).resolve().parents[1]
VARIANTES = RACINE / "data" / "annotations" / "f5_robustesse" / "variantes_v1.csv"
SORTIE = RACINE / "docs" / "rapport"
FORMES = ("originale", "synonymes", "ordre")
STATUT = f"descriptif, calculé après coup le {date.today().isoformat()} (D-037) ; validation ; aucun réglage"


def lire_variantes() -> list[dict]:
    """Lit les variantes et vérifie qu'elles sont toutes écrites et portent sur la validation.

    Returns:
        Les lignes du fichier.

    Raises:
        SystemExit: Si une variante manque ou si une question n'est pas de validation.
    """
    with open(VARIANTES, encoding="utf-8", newline="") as f:
        lignes = list(csv.DictReader(f))
    manquantes = [l["id_question"] for l in lignes if not (l["variante_synonymes"].strip() and l["variante_ordre"].strip())]
    if manquantes:
        raise SystemExit(f"Variantes non écrites : {', '.join(manquantes)}")
    jeu_de = lire_splits(RACINE / "data" / "splits" / "cuad_v1_splits.json")
    hors_val = [l["id_question"] for l in lignes if jeu_de.get(l["titre"]) != "val"]
    if hors_val:
        raise SystemExit(f"Questions hors validation : {', '.join(hors_val)} (règle 2)")
    return lignes


def resume(lignes: list[dict], forme: str) -> dict:
    """Agrégats d'une formulation.

    Args:
        lignes: Mesures par formulation (toutes les formes).
        forme: ``originale``, ``synonymes`` ou ``ordre``.

    Returns:
        Rappel@1, rappel@5, MRR, taux d'abstention et bonnes réponses du RAG.
    """
    l = [x for x in lignes if x["forme"] == forme]
    return {"forme": forme, "questions": len(l),
            "rappel@1": round(float(np.mean([x["rang"] == 1 for x in l])), 4),
            "rappel@5": round(float(np.mean([x["trouve_top5"] for x in l])), 4),
            "MRR": round(float(np.mean([1 / x["rang"] if x["rang"] else 0.0 for x in l])), 4),
            "taux_abstention_rag": round(float(np.mean([x["rag_abstention"] for x in l])), 4),
            "bonnes_reponses_rag": round(float(np.mean([x["rag_juste"] for x in l])), 4),
            "statut": STATUT}


def main() -> None:
    """Pose les 90 formulations et écrit les deux fichiers de résultats."""
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    from cg.extraction.transformer import choisir_appareil
    from cg.recherche.embeddings import Encodeur
    from cg.recherche.graphe import construire_graphe
    from cg.recherche.hybride import rechercher
    from cg.recherche.llm import discuter
    from cg.recherche.verification_nli import creer_verificateur

    etat = gel.verifier_modeles()
    if any(v != "conforme" for v in etat.values()):
        raise SystemExit(f"Modèles non conformes au gel (D-031) : {etat}")
    variantes = lire_variantes()
    with connecter() as connexion, connexion.cursor() as c:
        c.execute("SELECT titre, id FROM contrats WHERE source = 'cuad'")
        contrats = dict(c.fetchall())
    titres = sorted({v["titre"] for v in variantes})
    reference = {(q["titre"], q["categorie"]): q for q in questions(contrats, titres) if q["avec_reponse"]}
    encodeur = Encodeur()
    dossier_nli = RACINE / "models" / "f4-nli-legal-bert-small"
    appareil = choisir_appareil()
    verificateur = creer_verificateur(AutoTokenizer.from_pretrained(dossier_nli),
                                      AutoModelForSequenceClassification.from_pretrained(dossier_nli).to(appareil), appareil)
    mesures: list[dict] = []
    with connecter() as connexion:
        for v in variantes:
            q = reference[(v["titre"], v["categorie"])]
            for forme, texte in zip(FORMES, (q["requete"], v["variante_synonymes"], v["variante_ordre"])):
                trouves = rechercher(connexion, encodeur, q["contrat_id"], texte, 10, "hybride_bm25")
                rang = next((i for i, r in enumerate(trouves, start=1) if r.segment_id in q["or"]), None)
                debut = time.perf_counter()
                r = construire_graphe(lambda _q, t=trouves: t[:5], discuter, verificateur).invoke({"question": texte})["resultat"]
                mesures.append({"id_question": v["id_question"], "categorie": v["categorie"], "forme": forme,
                                "rang": rang, "trouve_top5": bool(rang and rang <= 5),
                                "rag_abstention": bool(r.abstention),
                                "rag_juste": (not r.abstention) and any(c.segment_id in q["or"] for c in r.citations),
                                "rag_raison": r.raison or "réponse vérifiée", "duree_s": round(time.perf_counter() - debut, 1)})
            print(v["id_question"], [(m["rang"], m["rag_abstention"]) for m in mesures[-3:]], flush=True)
    with open(SORTIE / "10_robustesse.csv", "w", newline="", encoding="utf-8") as f:
        ecrivain = csv.DictWriter(f, fieldnames=list(mesures[0]))
        ecrivain.writeheader()
        ecrivain.writerows(mesures)
    resumes = [resume(mesures, forme) for forme in FORMES]
    par_id = {(m["id_question"], m["forme"]): m for m in mesures}
    for r in resumes[1:]:
        ids = [v["id_question"] for v in variantes]
        r["stabilite_top5_vs_originale"] = round(float(np.mean(
            [par_id[(i, r["forme"])]["trouve_top5"] == par_id[(i, "originale")]["trouve_top5"] for i in ids])), 4)
        r["stabilite_abstention_vs_originale"] = round(float(np.mean(
            [par_id[(i, r["forme"])]["rag_abstention"] == par_id[(i, "originale")]["rag_abstention"] for i in ids])), 4)
    with open(SORTIE / "10_robustesse_resume.csv", "w", newline="", encoding="utf-8") as f:
        ecrivain = csv.DictWriter(f, fieldnames=list(resumes[-1]))
        ecrivain.writeheader()
        ecrivain.writerows(resumes)
    for r in resumes:
        print(r)


if __name__ == "__main__":
    main()
