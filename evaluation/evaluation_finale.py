"""Script : évaluation finale unique (D-033) — même protocole sur la validation (contrôle) et sur le test.

Lancement, depuis la racine du projet, avec le .venv, la base et Ollama démarrés :

    PYTHONPATH=src .venv/bin/python -u evaluation/evaluation_finale.py --jeu val            # contrôle
    PYTHONPATH=src .venv/bin/python -u evaluation/evaluation_finale.py --jeu test --ouvrir-test   # UNE fois

**Verrous du test** (règle 2, D-033) : ``--jeu test`` exige ``--ouvrir-test`` **et** la signature de Sara
dans D-033 (``docs/decisions.md``) **et** des modèles conformes au gel (``cg.gel.verifier_modeles``).
Le script n'a aucun paramètre réglable : modèles, seuils et métriques sont ceux de D-031 et D-033.

Parties (dans l'ordre) :
1. **F2** (CUAD, 3 familles) : modèle retenu (D-012), TF-IDF, mots-clés, BM25 ; précision, rappel, F1 par
   segment, rappel par annotation ; intervalles de confiance (bootstrap par contrat) pour le modèle retenu ;
2. **F2 confidentialité et F4** (ContractNLI : dev pour la validation, test officiel pour le test) ;
3. **Calibration** : ECE et Brier des certitudes (mesure seulement) ;
4. **F5** : les contrats du jeu sont indexés s'il le faut (test seulement : import des PDF, vecteurs) ;
   recherche (rappel@k, MRR, 5 méthodes) ; 200 questions (graine 0) : extractif et RAG avec vérification
   NLI ; fidélité automatique des réponses.
Sorties (chiffres seulement, aucun texte) : ``data/processed/evaluation_finale_<jeu>.json``,
``docs/analyses/evaluation_finale_<jeu>.md``, MLflow (expérience « evaluation-finale »).
"""

import argparse
import json
import random
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from baseline_bm25_f2 import requetes_par_famille, scores_bm25
from calibration_f2_nli import ece
from evaluer_rag_llm_f5 import mesures as mesures_reponses
from evaluer_recherche_bm25 import MODES, NOMS
from evaluer_recherche_bm25 import mesures as mesures_recherche

from cg import gel
from cg.calibration import certitude
from cg.datasets.contractnli import annotations_confidentialite, charger_contractnli
from cg.datasets.cuad import FAMILLE_DE, FAMILLES, SEUIL_CHEVAUCHEMENT, Annotation, categories_par_segment, charger_cuad, chevauchement
from cg.datasets.segments import charger_segments, etiquettes
from cg.datasets.splits import lire_splits
from cg.extraction.metriques import metriques_binaires
from cg.extraction.mots_cles import predire_mots_cles
from cg.extraction.mots_cles_confidentialite import predire_confidentialite
from cg.extraction.pipeline import SEUILS as SEUILS_RETENUS
from cg.extraction.pipeline import ExtracteurClauses
from cg.extraction.tfidf import creer_vectoriseur, entrainer_classifieur
from cg.extraction.transformer import choisir_appareil, predire_probas
from cg.ingestion.alignement import aligner, normaliser
from cg.ingestion.pdf import extraire_pdf, trouver_pdf
from cg.ingestion.segmentation import segmenter

RACINE = Path(__file__).resolve().parents[1]
DOSSIER_CUAD = RACINE / "data" / "raw" / "cuad" / "CUAD_v1"
CHEMIN_NLI = RACINE / "data" / "raw" / "contractnli" / "contract-nli.zip"
SEGMENTS_TRAIN_VAL = RACINE / "data" / "processed" / "cuad_pdf_segments_fusion0.jsonl"
SEUILS_TFIDF = {"durée": 0.30, "résiliation": 0.54, "responsabilité": 0.27}       # D-012
SEUILS_BM25 = {"durée": 10.903, "résiliation": 9.130, "responsabilité": 10.134}   # D-029
TAILLE_RAG = 200
NB_BOOTSTRAP = 1000


# --- Verrous --------------------------------------------------------------------------------------

def signature_d033() -> str | None:
    """Ligne de signature de D-033 si elle est remplie (nom et date), sinon ``None``."""
    texte = (RACINE / "docs" / "decisions.md").read_text(encoding="utf-8")
    m = re.search(r"\*\*Décision d'ouverture : (.+?)\*\*", texte[texte.index("## D-033"):])
    if not m or "____" in m.group(1):
        return None
    return m.group(1).strip()


def verifier_verrous(jeu: str, ouvrir_test: bool) -> str | None:
    """Arrête le script si le test est demandé sans les trois conditions de D-033."""
    etat = gel.verifier_modeles()
    if any(v != "conforme" for v in etat.values()):
        raise SystemExit(f"Modèles non conformes au gel (D-031) : {etat}")
    if jeu != "test":
        return None
    signature = signature_d033()
    if not ouvrir_test or signature is None:
        raise SystemExit("Test FERMÉ : --ouvrir-test et la signature de Sara dans D-033 sont tous deux requis.")
    return signature


# --- Outils ---------------------------------------------------------------------------------------

def intervalle(statistique, groupes: list[str]) -> tuple[float, float]:
    """Intervalle de confiance à 95 % par bootstrap sur les contrats (1 000 tirages, graine 0).

    Args:
        statistique: Fonction (indices des éléments retenus) -> valeur.
        groupes: Contrat de chaque élément.

    Returns:
        (borne basse, borne haute).
    """
    contrats = sorted(set(groupes))
    par_contrat = {c: [i for i, g in enumerate(groupes) if g == c] for c in contrats}
    generateur = random.Random(0)
    valeurs = []
    for _ in range(NB_BOOTSTRAP):
        tirage = [c for _ in contrats for c in [generateur.choice(contrats)]]
        valeurs.append(statistique([i for c in tirage for i in par_contrat[c]]))
    return float(np.percentile(valeurs, 2.5)), float(np.percentile(valeurs, 97.5))


def arrondir(objet):
    """Arrondit récursivement les nombres à 4 décimales (pour les sorties)."""
    if isinstance(objet, float):
        return round(objet, 4)
    if isinstance(objet, dict):
        return {k: arrondir(v) for k, v in objet.items()}
    if isinstance(objet, (list, tuple)):
        return [arrondir(v) for v in objet]
    return objet


# --- 1. F2 sur CUAD -------------------------------------------------------------------------------

def segments_cuad(jeu: str) -> tuple[pd.DataFrame, dict[str, list[list[int]]]]:
    """Segments PDF étiquetés du jeu, et pour chaque famille les segments de chaque annotation alignée.

    Pour la validation, les segments préparés (``cuad_pdf_segments_fusion0.jsonl``) sont relus ; pour le
    test, ils sont préparés ici avec **la même fonction** (``preparer_contrats``), après les verrous.
    """
    from cg.datasets.preparer_segments_pdf import preparer_contrats
    textes, annotations = charger_cuad(DOSSIER_CUAD / "CUAD_v1.json")
    jeu_de = lire_splits(RACINE / "data" / "splits" / "cuad_v1_splits.json")
    titres = sorted(t for t, j in jeu_de.items() if j == jeu)
    par_contrat: dict[str, list[Annotation]] = {}
    for a in annotations:
        if a.categorie in FAMILLE_DE and a.titre in titres:
            par_contrat.setdefault(a.titre, []).append(a)
    if jeu == "test":
        lignes, _, _ = preparer_contrats(titres, 0, textes, par_contrat, jeu_de)
        for ligne in lignes:
            for f in FAMILLES:
                ligne[f] = f in ligne["familles"]
        df = pd.DataFrame(lignes)
    else:
        df = charger_segments(SEGMENTS_TRAIN_VAL, {jeu}).reset_index(drop=True)
    par_annotation: dict[str, list[list[int]]] = {f: [] for f in FAMILLES}
    for titre, segs in df.groupby("titre"):
        cible = normaliser(extraire_pdf(trouver_pdf(DOSSIER_CUAD / "full_contract_pdf", titre), titre, mode="blocs").texte, "etendue")
        for a in par_contrat.get(titre, []):
            contexte = textes[titre]
            position = aligner(contexte[a.debut:a.fin], cible, "etendue", a.debut / len(contexte))
            if position is None:
                continue  # D-007 : annotation non alignée, exclue (comme sur la validation)
            d, f = position
            seuil = min(SEUIL_CHEVAUCHEMENT, f - d)
            par_annotation[FAMILLE_DE[a.categorie]].append(
                [int(i) for i, sd, sf in zip(segs.index, segs["debut"], segs["fin"]) if chevauchement(sd, sf, d, f) >= seuil])
    return df, par_annotation


def evaluer_f2(jeu: str) -> tuple[dict, dict]:
    """F2 sur CUAD : 4 systèmes × 3 familles ; intervalles de confiance pour le modèle retenu."""
    df, par_annotation = segments_cuad(jeu)
    y = etiquettes(df)
    textes = df["texte"].tolist()
    groupes = df["titre"].tolist()
    train = charger_segments(SEGMENTS_TRAIN_VAL, {"train"})
    vectoriseur = creer_vectoriseur(2)  # D-011 : bigrammes, C = 10, appris sur le train seulement
    X_train, X = vectoriseur.fit_transform(train["texte"]), vectoriseur.transform(textes)
    probas_retenues = ExtracteurClauses().probabilites(textes)
    bm25 = scores_bm25(df, requetes_par_famille())
    mots = predire_mots_cles(textes)
    predictions = {
        "retenu (D-012)": {f: probas_retenues[f] >= SEUILS_RETENUS[f] for f in FAMILLES},
        "TF-IDF": {f: entrainer_classifieur(X_train, train[f].to_numpy(), 10.0).predict_proba(X)[:, 1] >= SEUILS_TFIDF[f]
                   for f in FAMILLES},
        "BM25": {f: bm25[f] >= SEUILS_BM25[f] for f in FAMILLES},
        "mots-clés": mots,
    }

    def rappel_annotation(pred: np.ndarray, famille: str, garder: set[int] | None = None) -> float:
        liste = [idx for idx in par_annotation[famille] if garder is None or (idx and idx[0] in garder)]
        return float(np.mean([pred[idx].any() if idx else False for idx in liste])) if liste else 0.0

    resultats: dict[str, dict] = {}
    for systeme, pred in predictions.items():
        resultats[systeme] = {}
        for f in FAMILLES:
            m = metriques_binaires(y[f], pred[f])
            resultats[systeme][f] = {"precision": m["precision"], "rappel": m["rappel"], "f1": m["f1"],
                                     "rappel_annotation": rappel_annotation(pred[f], f), "annotations": len(par_annotation[f])}
        resultats[systeme]["macro"] = {k: float(np.mean([resultats[systeme][f][k] for f in FAMILLES]))
                                       for k in ("precision", "rappel", "f1", "rappel_annotation")}
    retenu = predictions["retenu (D-012)"]
    for f in FAMILLES:
        resultats["retenu (D-012)"][f]["IC95_f1"] = intervalle(
            lambda ind, f=f: metriques_binaires(y[f][ind], retenu[f][ind])["f1"], groupes)
    certitudes = {f: np.array([certitude(f"F2 {f}", float(p)) for p in probas_retenues[f]]) for f in FAMILLES}
    return arrondir({"segments": len(df), "contrats": df["titre"].nunique(), "systemes": resultats}), \
        {"certitudes": certitudes, "y": y}


# --- 2. Confidentialité et F4 sur ContractNLI ------------------------------------------------------

def evaluer_contractnli(jeu: str) -> tuple[dict, dict]:
    """F2 confidentialité (segments) et F4 (documents) ; ``dev`` pour la validation, ``test`` pour le test."""
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    from cg.nli.evaluation import metriques_etiquettes, metriques_evidences
    from cg.nli.modele import decider, probas_paires
    from cg.nli.paires import paires_document
    partition = "dev" if jeu == "val" else "test"
    documents, labels = charger_contractnli(CHEMIN_NLI, partition, ouvrir_test=(jeu == "test"))
    appareil = choisir_appareil()
    # Confidentialité (F2)
    textes, y, evidences, groupes = [], [], [], []
    for d in documents:
        segments = segmenter(d.titre, d.texte, coupe_aux_lignes=True)
        annotations = annotations_confidentialite(d)
        base = len(textes)
        textes += [s.texte for s in segments]
        groupes += [d.titre] * len(segments)
        y += [bool(c) for c in categories_par_segment(segments, annotations)]
        for a in annotations:
            seuil = min(SEUIL_CHEVAUCHEMENT, a.fin - a.debut)
            evidences.append([base + i for i, s in enumerate(segments) if chevauchement(s.debut, s.fin, a.debut, a.fin) >= seuil])
    y = np.array(y)
    chemin = RACINE / "models" / "f2-confidentialite-legal-bert-small"
    probas = predire_probas(AutoModelForSequenceClassification.from_pretrained(chemin).to(appareil),
                            AutoTokenizer.from_pretrained(chemin), textes, appareil, 256)[:, 0]
    confidentialite = {}
    for nom, pred in (("retenu (seuil 0,95)", probas >= SEUILS_RETENUS["confidentialité"]),
                      ("mots-clés", predire_confidentialite(textes))):
        m = metriques_binaires(y, pred)
        confidentialite[nom] = {"precision": m["precision"], "rappel": m["rappel"], "f1": m["f1"],
                                "rappel_evidence": float(np.mean([pred[i].any() if i else False for i in evidences]))}
    pred_retenu = probas >= SEUILS_RETENUS["confidentialité"]
    confidentialite["retenu (seuil 0,95)"]["IC95_f1"] = intervalle(
        lambda ind: metriques_binaires(y[ind], pred_retenu[ind])["f1"], groupes)
    # F4
    hypotheses = {h: v["hypothesis"] for h, v in sorted(labels.items())}
    couples = [(d, h) for d in documents for h in hypotheses]
    toutes, bornes = [], []
    for d, h in couples:
        p = paires_document(d, h, hypotheses[h])
        bornes.append((len(toutes), len(toutes) + len(p)))
        toutes.extend(p)
    dossier = RACINE / "models" / "f4-nli-legal-bert-small"
    probas_nli = probas_paires(AutoModelForSequenceClassification.from_pretrained(dossier).to(appareil),
                               AutoTokenizer.from_pretrained(dossier), toutes, appareil, 128)
    decisions = [decider(probas_nli[a:b], gel.SEUILS["F4 seuil document"], gel.SEUILS["F4 seuil évidence"]) for a, b in bornes]
    vraies = [d.choix.get(h, "NotMentioned") for d, h in couples]
    avec = [i for i, v in enumerate(vraies) if v != "NotMentioned"]
    groupes_f4 = [d.titre for d, _ in couples]
    f4 = {"etiquettes": metriques_etiquettes(vraies, [x.etiquette for x in decisions]),
          "evidences": metriques_evidences([set(couples[i][0].evidences.get(couples[i][1], [])) for i in avec],
                                           [set(decisions[i].evidences) for i in avec]),
          "couples": len(couples), "documents": len(documents)}
    f4["etiquettes"]["IC95_macro_f1"] = intervalle(
        lambda ind: metriques_etiquettes([vraies[i] for i in ind], [decisions[i].etiquette for i in ind])["macro_f1"], groupes_f4)
    affirmees = [i for i, x in enumerate(decisions) if x.etiquette != "NotMentioned"]
    calibration = {"F2 confidentialité": (np.array([certitude("F2 confidentialité", float(p)) for p in probas]), y),
                   "F4 NLI (document)": (np.array([certitude("F4 NLI (document)", decisions[i].score) for i in affirmees]),
                                         np.array([decisions[i].etiquette == vraies[i] for i in affirmees]))}
    return arrondir({"partition": partition, "segments": len(textes), "confidentialite": confidentialite, "f4": f4}), calibration


# --- 4. F5 -----------------------------------------------------------------------------------------

def indexer_contrats_test(titres: list[str]) -> int:
    """Importe en base les PDF de test absents (segments, vecteurs, métadonnées) : aucun apprentissage."""
    import pymupdf

    from cg.ingestion.metadonnees import enregistrer_metadonnees, lire_metadonnees
    from cg.ingestion.pdf import segmenter_pdf
    from cg.recherche.embeddings import Encodeur, vers_pgvector
    from cg.stockage.connexion import connecter
    from cg.stockage.depot import enregistrer_document
    encodeur, n = Encodeur(), 0
    with connecter() as connexion:
        with connexion.cursor() as c:
            c.execute("SELECT titre FROM contrats WHERE source = 'cuad'")
            deja = {t for (t,) in c.fetchall()}
        for titre in titres:
            if titre in deja:
                continue
            chemin = trouver_pdf(DOSSIER_CUAD / "full_contract_pdf", titre)
            document = extraire_pdf(chemin, titre, mode="blocs")
            contrat_id = enregistrer_document(connexion, document, segmenter_pdf(document), "cuad",
                                              f"pymupdf-{pymupdf.VersionBind}/blocs", chemin)
            enregistrer_metadonnees(connexion, contrat_id, lire_metadonnees(chemin, document.texte))
            with connexion.cursor() as c:
                c.execute("UPDATE contrats SET chemin_pdf = %s WHERE id = %s", (str(chemin.relative_to(RACINE)), contrat_id))
                c.execute("SELECT id, texte FROM segments WHERE contrat_id = %s", (contrat_id,))
                lignes = c.fetchall()
            vecteurs = encodeur.encoder([t for _, t in lignes])
            with connexion.transaction(), connexion.cursor() as c:
                c.executemany("UPDATE segments SET embedding = %s::vector WHERE id = %s",
                              [(vers_pgvector(v), i) for (i, _), v in zip(lignes, vecteurs)])
            n += 1
    return n


def evaluer_f5(jeu: str, taille_rag: int) -> dict:
    """Recherche (toutes les questions avec réponse) et réponses (200 questions, graine 0)."""
    from cg.recherche.embeddings import Encodeur
    from cg.recherche.extractive import repondre
    from cg.recherche.fidelite import controler
    from cg.recherche.graphe import construire_graphe
    from cg.recherche.hybride import rechercher
    from cg.recherche.llm import discuter
    from cg.recherche.questions_cuad import questions
    from cg.recherche.verification_nli import creer_verificateur
    from cg.stockage.connexion import connecter
    jeu_de = lire_splits(RACINE / "data" / "splits" / "cuad_v1_splits.json")
    titres = sorted(t for t, j in jeu_de.items() if j == jeu)
    indexes = indexer_contrats_test(titres) if jeu == "test" else 0
    with connecter() as connexion, connexion.cursor() as c:
        c.execute("SELECT titre, id FROM contrats WHERE source = 'cuad'")
        contrats = dict(c.fetchall())
    toutes = questions(contrats, titres)
    encodeur = Encodeur()
    vecteurs = {r: encodeur.encoder_requete(r) for r in {q["requete"] for q in toutes}}
    avec = [q for q in toutes if q["avec_reponse"]]
    rangs = {m: [] for m in MODES}
    with connecter() as connexion:
        for q in avec:
            for m in MODES:
                trouves = rechercher(connexion, encodeur, q["contrat_id"], q["requete"], 10, m, vecteurs[q["requete"]])
                rangs[m].append(next((i for i, r in enumerate(trouves, start=1) if r.segment_id in q["or"]), None))
    recherche = {NOMS[m]: mesures_recherche(rangs[m]) for m in MODES}
    # Réponses : 200 questions (graine 0), comme sur la validation (D-017, D-025).
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    dossier_nli = RACINE / "models" / "f4-nli-legal-bert-small"
    appareil = choisir_appareil()
    verificateur = creer_verificateur(AutoTokenizer.from_pretrained(dossier_nli),
                                      AutoModelForSequenceClassification.from_pretrained(dossier_nli).to(appareil), appareil)
    echantillon = random.Random(0).sample(toutes, TAILLE_RAG)[:taille_rag]
    sortie_jsonl = RACINE / "data" / "processed" / f"evaluation_finale_{jeu}_reponses.jsonl"
    deja = {}
    if sortie_jsonl.exists():  # reprise après une interruption technique (D-033, point 4)
        deja = {(r["titre"], r["categorie"]): r for r in map(json.loads, sortie_jsonl.read_text(encoding="utf-8").splitlines())}
    extractif, rag, fidelite, durees = [], [], [], []
    with connecter() as connexion:
        for q in echantillon:
            trouves = rechercher(connexion, encodeur, q["contrat_id"], q["requete"], 10, "hybride_bm25", vecteurs[q["requete"]])
            rep = repondre(trouves, gel.SEUILS["F5 extractif (similarité)"])
            extractif.append({"avec_reponse": q["avec_reponse"], "abstention": rep.abstention,
                              "juste": (not rep.abstention) and rep.citation.segment_id in q["or"]})
            cle = (q["titre"], q["categorie"])
            if cle not in deja:
                debut = time.perf_counter()
                r = construire_graphe(lambda _q, t=trouves: t[:5], discuter, verificateur).invoke({"question": q["requete"]})["resultat"]
                textes = [p.texte for p in trouves[:5] if p.segment_id in {c.segment_id for c in r.citations}]
                deja[cle] = {"titre": q["titre"], "categorie": q["categorie"], "abstention": r.abstention,
                             "raison": r.raison or "réponse vérifiée", "segments_cites": [c.segment_id for c in r.citations],
                             "fidele_elements": None if r.abstention else controler(r.reponse, textes).fidele,
                             "duree": time.perf_counter() - debut}
                with open(sortie_jsonl, "a", encoding="utf-8") as f:
                    f.write(json.dumps(deja[cle], ensure_ascii=False) + "\n")
            r = deja[cle]
            durees.append(r["duree"])
            rag.append({"avec_reponse": q["avec_reponse"], "abstention": r["abstention"],
                        "juste": (not r["abstention"]) and any(s in q["or"] for s in r["segments_cites"])})
            if not r["abstention"]:
                fidelite.append(r["fidele_elements"])
    groupes = [q["titre"] for q in echantillon]
    m_rag = mesures_reponses(rag)
    m_rag["IC95_exactitude_equilibree"] = intervalle(lambda ind: mesures_reponses([rag[i] for i in ind])["exactitude equilibree"], groupes)
    return arrondir({"contrats": len(titres), "contrats_indexes_maintenant": indexes, "questions": len(toutes),
                     "questions_avec_reponse": len(avec), "recherche": recherche,
                     "reponses": {"questions": len(echantillon), "avec_reponse": sum(q["avec_reponse"] for q in echantillon),
                                  "extractif (seuil 0,71)": mesures_reponses(extractif),
                                  "RAG + vérification NLI 0,85": m_rag,
                                  "temps_moyen_s": float(np.mean(durees)) if durees else 0.0,
                                  "fidelite_elements_critiques": float(np.mean(fidelite)) if fidelite else None}})


# --- Rapport ---------------------------------------------------------------------------------------

def rapport_markdown(resultats: dict) -> str:
    """Rapport lisible (chiffres seulement)."""
    l = [f"# Évaluation finale — jeu « {resultats['jeu']} » (D-033)\n",
         f"*Généré le {resultats['genere_le'][:19]} UTC par `evaluation/evaluation_finale.py` ; modèles : {resultats['gel']} ;"
         f" signature : {resultats['signature'] or 'sans objet (validation)'}.*\n"]
    if "f2" in resultats:
        l += ["## F2 — CUAD (3 familles)\n", "| Système | Famille | Précision | Rappel | F1 | Rappel par annotation |", "|---|---|---|---|---|---|"]
        for s, par_f in resultats["f2"]["systemes"].items():
            for f, m in par_f.items():
                ic = f" (IC95 {m['IC95_f1'][0]:.3f}–{m['IC95_f1'][1]:.3f})" if "IC95_f1" in m else ""
                l.append(f"| {s} | {f} | {m['precision']:.3f} | {m['rappel']:.3f} | {m['f1']:.3f}{ic} | {m['rappel_annotation']:.3f} |")
    if "contractnli" in resultats:
        c = resultats["contractnli"]
        l += [f"\n## F2 confidentialité — ContractNLI ({c['partition']})\n", "| Système | Précision | Rappel | F1 | Rappel par évidence |", "|---|---|---|---|---|"]
        for s, m in c["confidentialite"].items():
            l.append(f"| {s} | {m['precision']:.3f} | {m['rappel']:.3f} | {m['f1']:.3f} | {m['rappel_evidence']:.3f} |")
        e, ev = c["f4"]["etiquettes"], c["f4"]["evidences"]
        l += [f"\n## F4 — NLI ({c['partition']}, {c['f4']['couples']} couples)\n",
              f"- Macro-F1 : **{e['macro_f1']:.3f}** (IC95 {e['IC95_macro_f1'][0]:.3f}–{e['IC95_macro_f1'][1]:.3f}) ; exactitude {e['exactitude']:.3f}",
              f"- Évidences : précision {ev['precision']:.3f}, rappel {ev['rappel']:.3f}, F1 {ev['f1']:.3f}"]
    if "calibration" in resultats:
        l += ["\n## Calibration (certitudes affichées, mesure seulement)\n", "| Score | ECE | Brier |", "|---|---|---|"]
        l += [f"| {k} | {v['ECE']:.4f} | {v['Brier']:.4f} |" for k, v in resultats["calibration"].items()]
    if "f5" in resultats:
        f5 = resultats["f5"]
        l += [f"\n## F5 — recherche ({f5['questions_avec_reponse']} questions avec réponse, {f5['contrats']} contrats)\n",
              "| Recherche | rappel@1 | rappel@3 | rappel@5 | rappel@10 | MRR |", "|---|---|---|---|---|---|"]
        l += [f"| {k} | {m['rappel@1']:.3f} | {m['rappel@3']:.3f} | {m['rappel@5']:.3f} | {m['rappel@10']:.3f} | {m['MRR']:.3f} |"
              for k, m in f5["recherche"].items()]
        r = f5["reponses"]
        l += [f"\n## F5 — réponses ({r['questions']} questions, graine 0 ; {r['avec_reponse']} avec réponse)\n",
              "| Système | Exactitude équilibrée | Bonnes réponses | Bonnes abstentions | Réponses fausses / données | Taux de réponse |", "|---|---|---|---|---|---|"]
        for s in ("extractif (seuil 0,71)", "RAG + vérification NLI 0,85"):
            m = r[s]
            ic = f" (IC95 {m['IC95_exactitude_equilibree'][0]:.3f}–{m['IC95_exactitude_equilibree'][1]:.3f})" if "IC95_exactitude_equilibree" in m else ""
            l.append(f"| {s} | {m['exactitude equilibree']:.3f}{ic} | {m['bonnes reponses (avec reponse)']:.3f} | "
                     f"{m['bonnes abstentions (sans reponse)']:.3f} | {m['reponses fausses / reponses donnees']:.3f} | {m['taux de reponse']:.3f} |")
        if r["fidelite_elements_critiques"] is not None:
            l.append(f"\n- Fidélité automatique (éléments critiques retrouvés dans les passages cités) : {r['fidelite_elements_critiques']:.3f} ; temps moyen {r['temps_moyen_s']:.1f} s")
    return "\n".join(l) + "\n"


def main() -> None:
    """Applique le protocole de D-033 au jeu demandé."""
    parseur = argparse.ArgumentParser(description="Évaluation finale (D-033).")
    parseur.add_argument("--jeu", choices=("val", "test"), required=True)
    parseur.add_argument("--ouvrir-test", action="store_true")
    parseur.add_argument("--parties", default="f2,contractnli,calibration,f5")
    parseur.add_argument("--taille-rag", type=int, default=TAILLE_RAG,
                         help="contrôle sur la validation seulement ; pour le test, toujours 200")
    arguments = parseur.parse_args()
    signature = verifier_verrous(arguments.jeu, arguments.ouvrir_test)
    if arguments.jeu == "test" and (arguments.taille_rag != TAILLE_RAG or arguments.parties != parseur.get_default("parties")):
        raise SystemExit("Pour le test, le protocole complet de D-033 est obligatoire (toutes les parties, 200 questions).")
    parties = arguments.parties.split(",")
    resultats = {"jeu": arguments.jeu, "genere_le": datetime.now(timezone.utc).isoformat(), "gel": gel.VERSION_GEL,
                 "signature": signature, "modeles": gel.verifier_modeles()}
    calibrage = {}
    if "f2" in parties:
        print("F2 (CUAD)…", flush=True)
        resultats["f2"], extra = evaluer_f2(arguments.jeu)
        calibrage.update({f"F2 {f}": (extra["certitudes"][f], extra["y"][f]) for f in FAMILLES})
    if "contractnli" in parties:
        print("Confidentialité et F4 (ContractNLI)…", flush=True)
        resultats["contractnli"], extra = evaluer_contractnli(arguments.jeu)
        calibrage.update(extra)
    if "calibration" in parties and calibrage:
        resultats["calibration"] = arrondir({k: {"ECE": ece(p, y.astype(int)), "Brier": float(np.mean((p - y.astype(int)) ** 2))}
                                             for k, (p, y) in calibrage.items()})
    if "f5" in parties:
        print("F5 (recherche et réponses)…", flush=True)
        resultats["f5"] = evaluer_f5(arguments.jeu, arguments.taille_rag)
    (RACINE / "data" / "processed" / f"evaluation_finale_{arguments.jeu}.json").write_text(
        json.dumps(resultats, ensure_ascii=False, indent=2), encoding="utf-8")
    nom = "test_final.md" if arguments.jeu == "test" else "evaluation_finale_val_controle.md"
    (RACINE / "docs" / "analyses" / nom).write_text(rapport_markdown(resultats), encoding="utf-8")
    import mlflow
    mlflow.set_tracking_uri(f"sqlite:///{RACINE / 'mlflow.db'}")
    mlflow.set_experiment("evaluation-finale")
    with mlflow.start_run(run_name=f"evaluation-finale-{arguments.jeu}"):
        mlflow.log_params({"jeu": arguments.jeu, "gel": gel.VERSION_GEL, "parties": arguments.parties,
                           "taille_rag": arguments.taille_rag, "signature": "oui" if signature else "sans objet"})
        mlflow.log_dict(resultats, f"evaluation_finale_{arguments.jeu}.json")
        mlflow.log_artifact(str(RACINE / "docs" / "analyses" / nom))
    print(rapport_markdown(resultats))


if __name__ == "__main__":
    main()
