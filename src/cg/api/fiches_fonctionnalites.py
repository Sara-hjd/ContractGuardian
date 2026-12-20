"""Fiches « Fonctionnalités et métriques » du tableau de bord administrateur (D-037).

Place dans le projet : pour chaque fonctionnalité F1 à F7, ce module relie nos mesures au **référentiel
d'évaluation** du modèle de rapport de PFA (A : Machine Learning ; B : NLP, LLM, RAG ; C : application) :
type de tâche, métriques choisies et pourquoi, résultats (baseline face au modèle retenu, validation face au
test), essais d'entraînement, conformité au référentiel, lecture et limites.

Règles (D-033, D-037) :

- les chiffres sont **lus**, jamais recalculés à partir des modèles : fichiers de l'évaluation finale
  (``data/processed/evaluation_finale_*``), ``mlflow.db`` ouvert en lecture seule, base de l'application ;
  les rares chiffres absents de ces fichiers citent leur fichier d'analyse (``docs/analyses/…``) ;
- **tout calcul fait après le test sur des résultats enregistrés est descriptif, étiqueté comme tel, et ne sert à
  aucun réglage** (ici : latence p50 / p95 et répartition des issues du RAG) ;
- l'administrateur ne voit aucun contenu de contrat : seulement des compteurs.
"""

import json
import sqlite3
from collections import Counter
from pathlib import Path

import numpy as np
import psycopg

from cg import config, gel
from cg.api import tableau_de_bord
from cg.recherche.graphe import CONSIGNES

RESULTATS: Path = config.RACINE / "data" / "processed"
ANNOTATIONS: Path = config.RACINE / "data" / "annotations"
MENTION_APRES_COUP = ("Calculé après coup le 2026-12-20 à partir des résultats enregistrés de l'évaluation finale ; "
                      "n'a servi à aucun réglage.")
REGLE_D037 = ("Tout calcul fait après le test sur des résultats enregistrés est descriptif, étiqueté comme tel, "
              "et ne sert à aucun réglage.")
MENTION_ESSAIS = ("Essais mesurés sur la validation (ou le dev de ContractNLI, ou le train pour un réglage), "
                  "jamais sur le test : c'est sur eux que les modèles et les seuils ont été choisis.")
REFERENTIEL = "Modèle de plan du rapport de PFA, EMSI 2026-2027 : « Référentiel d'évaluation » A, B et C (pages 6 à 8)."

# Statuts d'une métrique ou d'un élément d'analyse du référentiel.
STATUTS = {
    "mesuree": "Mesurée",
    "apres_coup": "Calculée après coup",
    "remplacee": "Remplacée",
    "non_pertinente": "Non pertinente",
    "non_mesuree": "Non mesurée",
    "a_faire": "À faire",
}

# Contrôle complet de la traçabilité (tous les segments de la base, 60 s : trop lent pour chaque affichage).
CONTROLE_COMPLET = {"date": "2026-12-20", "segments": 117370, "contrats": 526, "non_tracables": 0,
                    "commande": "même requête que cg.stockage.depot.compter_segments_non_tracables, sur toute la base"}
# Dernière exécution complète des tests (mise à jour à chaque séance qui les relance).
TESTS = {"date": "2026-12-20", "pytest": "124 réussis sur 124", "playwright": "10 réussis sur 10",
         "lint": "0 problème", "build": "réussi"}

# Issues du RAG (champ « raison » des réponses enregistrées), regroupées en 4 catégories lisibles.
ISSUES_RAG = {
    "réponse vérifiée": "Réponse donnée (citation et NLI vérifiées)",
    "le LLM s'abstient": "Abstention du LLM",
    "réponse non impliquée par les passages cités (NLI)": "Refusée par la vérification NLI",
    "citation non retrouvée mot pour mot": "Refusée : citation invalide",
    "citation mal formée": "Refusée : citation invalide",
    "citation d'un passage inexistant": "Refusée : citation invalide",
    "réponse sans citation": "Refusée : citation invalide",
}


def metrique(nom: str, statut: str, definition: str, pourquoi: str, sens: str | None = None, limite: str | None = None,
             principale: bool = False) -> dict:
    """Une métrique proposée par le référentiel (ou ajoutée par nous), avec son statut dans le projet.

    Args:
        nom: Nom de la métrique.
        statut: Clé de ``STATUTS``.
        definition: Définition en une phrase simple.
        pourquoi: Pourquoi on l'utilise, la remplace ou l'écarte ici.
        sens: ``"haut"`` (plus haut = mieux), ``"bas"`` (plus bas = mieux) ou ``None``.
        limite: Ce que la métrique ne dit pas.
        principale: Vrai pour la métrique principale de la fonctionnalité.

    Returns:
        Un dictionnaire prêt pour l'affichage.
    """
    return {"nom": nom, "statut": statut, "definition": definition, "pourquoi": pourquoi, "sens": sens,
            "limite": limite, "principale": principale}


def analyse(attendu: str, statut: str, commentaire: str) -> dict:
    """Un « élément d'analyse attendu » du référentiel et ce qu'on en a fait."""
    return {"attendu": attendu, "statut": statut, "commentaire": commentaire}


def essai(jeu: str, nom: str, valeurs: dict[str, float | None], commentaire: str, retenu: bool = False) -> dict:
    """Un essai d'entraînement ou de réglage (jamais sur le test)."""
    return {"jeu": jeu, "nom": nom, "valeurs": valeurs, "commentaire": commentaire, "retenu": retenu}


# --- Lectures (aucune écriture) -------------------------------------------------------------------------------

def _json(nom: str) -> dict | None:
    chemin = RESULTATS / nom
    return json.loads(chemin.read_text(encoding="utf-8")) if chemin.exists() else None


def metriques_mlflow(chemin: Path = tableau_de_bord.MLFLOW) -> dict[tuple[str, str], dict[str, float]]:
    """Dernières valeurs des métriques de chaque exécution MLflow, lues en lecture seule.

    Quand deux exécutions portent le même nom (relance), la plus récente l'emporte.

    Args:
        chemin: Base SQLite de MLflow.

    Returns:
        ``{(expérience, exécution): {métrique: valeur}}`` ; vide si la base est absente.
    """
    if not chemin.exists():
        return {}
    with sqlite3.connect(f"file:{chemin}?mode=ro", uri=True) as db:
        lignes = db.execute("""SELECT e.name, r.name, m.key, m.value FROM runs r
                               JOIN experiments e ON e.experiment_id = r.experiment_id
                               JOIN latest_metrics m ON m.run_uuid = r.run_uuid
                               WHERE r.lifecycle_stage = 'active' ORDER BY r.start_time""").fetchall()
    resultat: dict[tuple[str, str], dict[str, float]] = {}
    for experience, execution, cle, valeur in lignes:  # ordre chronologique : la relance la plus récente écrase
        resultat.setdefault((experience, execution), {})[cle] = round(float(valeur), 4)
    return resultat


def reponses_enregistrees(jeu: str) -> list[dict]:
    """Réponses du RAG enregistrées par l'évaluation finale (métadonnées : durée, raison, abstention)."""
    chemin = RESULTATS / f"evaluation_finale_{jeu}_reponses.jsonl"
    if not chemin.exists():
        return []
    return [json.loads(ligne) for ligne in chemin.read_text(encoding="utf-8").splitlines() if ligne.strip()]


def latence_et_issues(jeu: str) -> dict | None:
    """Latence p50 / p95 et répartition des issues du RAG, **calculées après coup** (D-037).

    Args:
        jeu: ``"val"`` ou ``"test"``.

    Returns:
        Effectif, moyenne, p50, p95, maximum (secondes) et issues regroupées ; ``None`` sans fichier.
    """
    reponses = reponses_enregistrees(jeu)
    if not reponses:
        return None
    durees = np.array([r["duree"] for r in reponses], dtype=float)
    issues = Counter(ISSUES_RAG.get(r["raison"], r["raison"]) for r in reponses)
    detail = Counter(r["raison"] for r in reponses)
    return {"questions": len(reponses), "moyenne_s": round(float(durees.mean()), 2),
            "p50_s": round(float(np.percentile(durees, 50)), 2), "p95_s": round(float(np.percentile(durees, 95)), 2),
            "max_s": round(float(durees.max()), 2), "issues": dict(issues), "issues_detail": dict(detail),
            "mention": MENTION_APRES_COUP}


def etat_annotations(dossier: str, attendus: tuple[str, ...]) -> dict:
    """Fichiers d'annotation humaine présents (Sara et Ilyas), sans les lire."""
    chemin = ANNOTATIONS / dossier
    presents = {nom: (chemin / nom).exists() for nom in attendus}
    return {"dossier": f"data/annotations/{dossier}/", "fichiers": presents, "complet": all(presents.values())}


def tracabilite_en_direct(connexion: psycopg.Connection) -> dict:
    """Traçabilité vérifiée **en direct** sur les contrats importés dans l'application, et traces des exécutions.

    Args:
        connexion: Connexion à la base.

    Returns:
        Segments vérifiés, segments non traçables, exécutions tracées avec la version du gel, décisions de revue.
    """
    with connexion.cursor() as c:
        c.execute("""SELECT count(*), count(*) FILTER (WHERE substring(c.texte_complet FROM s.debut + 1 FOR s.fin - s.debut)
                                                         <> s.texte OR s.debut < p.debut OR s.fin > p.fin),
                            count(DISTINCT s.contrat_id)
                     FROM segments s JOIN contrats c ON c.id = s.contrat_id AND c.source = 'import'
                     JOIN pages p ON p.contrat_id = s.contrat_id AND p.numero = s.page""")
        segments, non_tracables, contrats = c.fetchone()
        c.execute("SELECT count(*), count(*) FILTER (WHERE versions ? 'gel') FROM executions")
        executions, avec_gel = c.fetchone()
        c.execute("SELECT count(*) FROM resultats")
        resultats = c.fetchone()[0]
        c.execute("SELECT count(*) FROM decisions_revue")
        revues = c.fetchone()[0]
    return {"segments": segments, "non_tracables": non_tracables, "contrats": contrats, "executions": executions,
            "executions_avec_gel": avec_gel, "resultats": resultats, "decisions_revue": revues}


# --- Fiches ---------------------------------------------------------------------------------------------------

def _f1(m: dict) -> dict:
    segmentation = [
        essai("validation", "Entraîné sur le texte CUAD, appliqué aux segments PDF",
              {"rappel par annotation (macro)": m.get(("F2-extraction-segments-pdf", "cuad->pdf"), {}).get("val_macro_rappel_annotation")},
              "Référence : modèle appris sur le texte de CUAD (D-011)."),
        essai("validation", "Segments PDF par blocs, sans fusion",
              {"rappel par annotation (macro)": m.get(("F2-extraction-segments-pdf", "pdf-fusion0"), {}).get("val_macro_rappel_annotation")},
              "Mêmes segments à l'entraînement et dans l'application (D-011, option 2).", retenu=True),
        *[essai("validation", f"Segments PDF par blocs, fusion {n}",
                {"rappel par annotation (macro)": m.get(("F2-extraction-segments-pdf", f"pdf-fusion{n}"), {}).get("val_macro_rappel_annotation")},
                "Fusion des petits fragments : aucun gain mesurable.") for n in (20, 40, 80)],
    ]
    return {
        "cle": "F1", "nom": "Lecture du PDF et provenance", "etat": "Terminé",
        "role": ("Lire le PDF avec PyMuPDF, le découper en segments (blocs de texte) et garder pour chacun sa page et "
                 "ses positions de début et de fin. Toutes les autres fonctionnalités citent ces segments."),
        "exemple": ("Un article sur la durée, en page 8, devient un segment « page 8, caractères n à m » : toute clause "
                    "ou réponse qui le cite renvoie exactement à cet endroit du contrat."),
        "referentiel": [{"tableau": "A", "ligne": "OCR / transcription"}, {"tableau": "C", "ligne": "Application (exactitude)"}],
        "analogie": ("Lire un PDF, c'est une transcription : le texte obtenu doit être exactement celui du document. Nos "
                     "PDF sont numériques (pas de reconnaissance de caractères) : la mesure adaptée du référentiel est "
                     "donc l'exact match — un passage annoté est retrouvé tel quel, ou il ne l'est pas, sans jamais deviner "
                     "une position."),
        "unite": "Annotation CUAD (alignement), segment (traçabilité), contrat (temps).",
        "metriques": [
            metrique("Taux d'alignement exact (exact match)", "mesuree",
                     "Part des passages annotés par CUAD retrouvés mot pour mot dans le texte lu par PyMuPDF, après "
                     "normalisation (espaces, guillemets, tirets).",
                     "C'est l'exact match du référentiel. Sans alignement, les segments PDF n'ont pas d'étiquettes : "
                     "ni entraînement ni évaluation de F2 possibles.", "haut",
                     "Mesuré sur les contrats du train ; les annotations non retrouvées (≈ 2 %) sont exclues, jamais "
                     "placées au hasard (D-007).", principale=True),
            metrique("Segments non traçables", "mesuree",
                     "Segments dont le texte n'est pas exactement texte[début:fin] du contrat, ou qui sortent de leur page.",
                     "Règle absolue n° 1 : toute sortie doit renvoyer à un segment avec sa provenance. L'objectif est 0.",
                     "bas", "Vérifie la cohérence des positions, pas la qualité de la lecture du PDF lui-même."),
            metrique("Temps d'extraction", "mesuree", "Temps de lecture d'un contrat par PyMuPDF.",
                     "Mesure d'efficacité demandée par le chapitre 7 (section 7.7).", "bas"),
            metrique("CER / WER (taux d'erreur par caractère / par mot)", "non_pertinente",
                     "Erreurs d'une reconnaissance de caractères comparée à une transcription de référence.",
                     "Aucune reconnaissance de caractères ici : PyMuPDF lit le texte numérique. Les pages sans texte "
                     "(scans) sont détectées et signalées ; l'OCR est hors périmètre."),
        ],
        "analyses": [
            analyse("Erreurs par caractère / mot", "mesuree",
                    "Cause principale des échecs : les guillemets typographiques du PDF (71 % d'alignement avec la "
                    "seule normalisation des espaces, 98 % avec la normalisation étendue) ; un défaut du texte CUAD "
                    "lui-même (espace inséré dans un ordinal) explique un échec observé."),
            analyse("Performance par qualité d'entrée", "mesuree",
                    "46 pages sans texte dans 21 contrats (39 blanches, 7 images : scans probables) ; aucun contrat "
                    "entièrement scanné. L'application prévient l'utilisateur."),
        ],
        "resultats": {
            "tableau": [
                {"mesure": "Alignement exact, normalisation des espaces (9 catégories, train)", "valeur": "1 603 / 2 269 = 70,7 %"},
                {"mesure": "Alignement exact, normalisation étendue (9 catégories, train)", "valeur": "2 230 / 2 269 = 98,3 %", "retenu": True},
                {"mesure": "Alignement exact, normalisation étendue (41 catégories, train)", "valeur": "9 473 / 9 539 = 99,3 %"},
                {"mesure": "PDF retrouvés à partir des titres CUAD", "valeur": "510 / 510"},
                {"mesure": "Segments coupés au plafond : texte brut / blocs PyMuPDF (D-008)", "valeur": "18,8 % / 2 %"},
                {"mesure": "Temps de lecture PyMuPDF", "valeur": "≈ 0,1 s par contrat (0,3 s pour 75 pages)"},
            ],
            "sources": ["docs/analyses/verification_pdf_pymupdf.md", "docs/decisions.md (D-007, D-008)"],
        },
        "essais": {"mention": MENTION_ESSAIS, "mesures": ["rappel par annotation (macro)"], "lignes": segmentation,
                   "lecture": ("Le choix de la segmentation a été jugé sur ce qu'il change pour F2 (rappel par annotation "
                               "sur la validation). Les F1 par segment ne se comparent pas d'une segmentation à l'autre "
                               "(segments différents).")},
        "meilleur": ("Normalisation étendue (98,3 % d'annotations retrouvées) et segmentation par blocs PyMuPDF sans "
                     "fusion (2 % de segments coupés au plafond)."),
        "lecture": ["La provenance est exacte : 0 segment non traçable, en direct sur l'application et sur toute la base.",
                    "Les 2 % d'annotations non retrouvées sont comptés et exclus : aucune position n'est inventée."],
        "limites": ["PDF scannés non traités (OCR hors périmètre) : ils sont signalés.",
                    "Alignement mesuré sur le train de CUAD ; la mise en page de PDF générés à partir de HTML (corpus "
                    "personnel) donne de gros blocs, moins lisibles au surlignage."],
    }


def _f2(m: dict, q: dict) -> dict:
    t = ("F2-transformer",)
    critere = m.get(("F2-extraction", "critere-D012-validation-tfidf-transformer"), {})
    racine = m.get(t + ("cuad-legal-bert-small-poids-racine",), {})
    fort = m.get(t + ("cuad-legal-bert-small",), {})
    elargi = m.get(t + ("cuad-legal-bert-small-seuils-elargis",), {})
    cal = m.get(("calibration", "platt-2plis-validation-dev"), {})
    seuil_conf = m.get(("F2-extraction", "seuil-confidentialite-dev-critere-D012"), {})
    mots = m.get(("F2-extraction-baselines", "baseline-1-mots-cles"), {})
    tfidf = m.get(("F2-extraction-baselines", "baseline-2-tfidf-logreg"), {})
    conf = m.get(t + ("confidentialite-legal-bert-small",), {})
    mc_a = m.get(("F2-confidentialite", "mots-cles-A-nda-seulement"), {})
    essais = [
        essai("validation", "Mots-clés (baseline 1, texte CUAD)", {"macro-F1": mots.get("val_macro_f1")},
              "Bon rappel, précision très faible : « term » et « liable » sont partout."),
        essai("validation", "TF-IDF + régression logistique (baseline 2, texte CUAD)", {"macro-F1": tfidf.get("val_macro_f1")},
              "Baseline forte, réentraînée ensuite sur les segments PDF (D-011)."),
        essai("validation", "Legal-BERT small, poids des positifs ≈ 100",
              {"macro-F1": fort.get("val_macro_f1"), "rappel par annotation (macro)": fort.get("val_macro_rappel_annotation")},
              "Poids trop fort : le modèle dit « oui » trop souvent (résiliation : 156 fausses alertes pour 52 justes)."),
        essai("validation", "… même modèle, grille de seuils élargie",
              {"macro-F1": elargi.get("val_macro_f1"), "rappel par annotation (macro)": elargi.get("val_macro_rappel_annotation")},
              "Le seuil ne compense pas un poids mal choisi."),
        essai("validation", "Legal-BERT small, poids = racine du rapport (≈ 10)",
              {"macro-F1": racine.get("val_macro_f1"), "rappel par annotation (macro)": racine.get("val_macro_rappel_annotation")},
              "Fausses alertes de résiliation divisées par deux ; macro-F1 encore en hausse à l'époque 3.", retenu=True),
        essai("validation", "Critère D-012, durée : Transformer / TF-IDF",
              {"rappel par annotation": critere.get("Transformer_dure_rappel_annotation"), "TF-IDF": critere.get("TFIDF_dure_rappel_annotation")},
              "Seuil le plus bas qui garde 0,50 de précision ; le Transformer retrouve plus de clauses → retenu.", retenu=True),
        essai("validation", "Critère D-012, résiliation : Transformer / TF-IDF",
              {"rappel par annotation": critere.get("Transformer_rsiliation_rappel_annotation"), "TF-IDF": critere.get("TFIDF_rsiliation_rappel_annotation")},
              "Le Transformer est nettement moins bon ici → TF-IDF retenu pour la résiliation.", retenu=True),
        essai("validation", "Critère D-012, responsabilité : Transformer / TF-IDF",
              {"rappel par annotation": critere.get("Transformer_responsabilit_rappel_annotation"), "TF-IDF": critere.get("TFIDF_responsabilit_rappel_annotation")},
              "Écart faible, en faveur du Transformer → retenu.", retenu=True),
        essai("dev ContractNLI", "Confidentialité : mots-clés (A, NDA seulement)", {"F1": mc_a.get("f1")},
              "Rappel 0,877 mais précision 0,433."),
        essai("dev ContractNLI", "Confidentialité : TF-IDF", {"F1": conf.get("val_confidentialite_tfidf_f1")}, "Baseline forte."),
        essai("dev ContractNLI", "Confidentialité : Legal-BERT small, seuil 0,95 (F1 maximal)", {"F1": conf.get("val_confidentialite_f1")},
              "Meilleur modèle ; exception au critère commun justifiée par le domaine (D-019).", retenu=True),
        essai("dev ContractNLI", "Confidentialité : même modèle, seuil 0,07 (critère D-012 à la lettre)", {"F1": seuil_conf.get("f1")},
              "Une alerte sur deux fausse, déjà dans des NDA : non retenu."),
        essai("validation", "Calibration de Platt : ECE de la durée, brut → calibré",
              {"ECE brute": cal.get("F2_dur_e_ece_brut"), "ECE calibrée": cal.get("F2_dur_e_ece_calibre")},
              "Rend la certitude affichée honnête (D-030), sans changer les détections.", retenu=True),
        essai("dev ContractNLI", "Calibration de Platt : ECE de la confidentialité, brut → calibré",
              {"ECE brute": cal.get("F2_confidentialit__ece_brut"), "ECE calibrée": cal.get("F2_confidentialit__ece_calibre")},
              "Le gain le plus net de la calibration en F2.", retenu=True),
    ]
    indicateurs = [i for i in q.get("indicateurs", []) if i["fonction"] == "F2"]
    calibration = [c for c in q.get("calibration", []) if c["modele"].startswith("F2")]
    courbes = [c for c in q.get("courbes", []) if c["modele"].startswith("F2")]
    return {
        "cle": "F2", "nom": "Extraction des clauses", "etat": "Terminé (figé, évalué sur le test)",
        "role": ("Repérer, dans chaque segment, les clauses de durée, de résiliation, de responsabilité et de "
                 "confidentialité, avec une certitude affichée et la citation exacte."),
        "exemple": ("Un segment qui fixe la date de fin du contrat est signalé « durée », avec une certitude (élevée, "
                    "moyenne ou faible), sa page et ses positions ; l'analyste le marque ensuite « à vérifier » ou non."),
        "referentiel": [{"tableau": "A", "ligne": "Classification binaire / multiclasse"}, {"tableau": "B", "ligne": "NLP discriminatif"}],
        "analogie": ("Chaque famille est une classification binaire d'un segment (clause de cette famille : oui / non). "
                     "Les classes sont très déséquilibrées : 97 % des segments n'appartiennent à aucune famille. Le "
                     "référentiel demande alors des métriques adaptées au déséquilibre, des résultats par classe, une "
                     "matrice de confusion et un seuil choisi sur la validation ; pour un modèle entraîné, les courbes "
                     "de perte et de métrique et le critère de choix du meilleur checkpoint."),
        "unite": "Segment (précision, rappel, F1) et clause annotée par CUAD (rappel par annotation) ; famille par famille, puis moyenne (macro).",
        "metriques": [
            metrique("Rappel par annotation", "mesuree",
                     "Part des clauses annotées par CUAD dont au moins un segment est détecté.",
                     "Pour un outil d'aide à la lecture, manquer une clause coûte plus cher qu'une fausse alerte que "
                     "l'analyste écarte d'un clic (« à vérifier »). C'est le critère de choix de D-012.", "haut",
                     "Ne dit rien des fausses alertes : toujours le lire avec la précision.", principale=True),
            metrique("Précision", "mesuree", "Parmi les segments signalés, part qui sont vraiment de la famille.",
                     "Contrainte du critère D-012 : au moins 0,50 sur la validation.", "haut",
                     "Baisse au test (0,34 à 0,44) : les seuils étaient les plus bas atteignant 0,50 sur la validation."),
            metrique("Rappel (par segment)", "mesuree", "Parmi les segments de la famille, part qui sont signalés.",
                     "Complète la précision au niveau du segment.", "haut"),
            metrique("F1 par famille et macro-F1", "mesuree",
                     "Moyenne harmonique de la précision et du rappel ; macro = moyenne simple des familles.",
                     "Le macro donne le même poids à chaque famille, même la plus rare (résiliation).", "haut",
                     "Dépend du découpage en segments."),
            metrique("Intervalle de confiance à 95 %", "mesuree",
                     "Bootstrap par contrat (1 000 tirages) : plage où la vraie valeur a 95 % de chances de se trouver.",
                     "Le référentiel demande une incertitude ; tirer des contrats (et non des segments) respecte leur dépendance."),
            metrique("Calibration : ECE et score de Brier", "mesuree",
                     "Écart entre la certitude affichée et la fréquence réelle (ECE) ; erreur quadratique des probabilités (Brier).",
                     "L'interface affiche une certitude : elle doit être honnête (D-030).", "bas"),
            metrique("Exactitude (accuracy)", "non_pertinente", "Part des segments bien classés.",
                     "Avec 97 % de segments « aucune famille », répondre toujours « non » donnerait 0,97 : l'exactitude "
                     "ne mesure rien ici."),
            metrique("Balanced accuracy et ROC-AUC", "remplacee", "Mesures qui comptent aussi les vrais négatifs.",
                     "Remplacées par la précision et le rappel : avec autant de vrais négatifs, elles restent hautes "
                     "même quand une alerte sur deux est fausse."),
            metrique("PR-AUC / AP (aire sous la courbe précision-rappel)", "non_mesuree",
                     "Résume la précision et le rappel pour tous les seuils possibles.",
                     "Adaptée au déséquilibre, mais absente du protocole figé avant le test (D-033). Les scores du test "
                     "n'ont pas été sauvegardés : la calculer imposerait de relancer les modèles sur le test, ce qui est "
                     "exclu (D-037)."),
        ],
        "analyses": [
            analyse("Matrice de confusion", "non_mesuree",
                    "Non enregistrée : l'évaluation finale n'a sauvegardé que les agrégats (précision, rappel, F1, IC). "
                    "Elle ne se déduit pas de la précision et du rappel, car l'effectif des segments positifs n'est pas "
                    "enregistré. Rien n'est relancé sur le test (D-037)."),
            analyse("Résultats par classe", "mesuree", "Par famille : durée, résiliation, responsabilité, confidentialité."),
            analyse("Seuil choisi sur la validation", "mesuree",
                    f"Seuils figés (D-031) : durée {gel.SEUILS['F2 durée']}, résiliation {gel.SEUILS['F2 résiliation']}, "
                    f"responsabilité {gel.SEUILS['F2 responsabilité']}, confidentialité {gel.SEUILS['F2 confidentialité']} (dev ContractNLI)."),
            analyse("Métriques adaptées au déséquilibre", "mesuree", "Précision, rappel, F1 par famille ; pas d'exactitude."),
            analyse("Courbes de perte et de métrique (entraînement / validation)", "mesuree",
                    "Perte d'entraînement et macro-F1 de validation par époque (MLflow). La perte de validation n'a pas été enregistrée."),
            analyse("Critère de sélection du meilleur checkpoint", "mesuree", "Meilleure époque selon le macro-F1 de validation (D-012)."),
            analyse("Comparaison à des baselines", "mesuree", "Mots-clés, BM25 et TF-IDF, sur les mêmes segments du test."),
        ],
        "resultats": {"indicateurs": indicateurs, "methodes": q.get("methodes"), "methodes_ordre": q.get("methodes_ordre"),
                      "familles": q.get("familles"), "calibration": calibration, "courbes": courbes,
                      "seuils": {k: v for k, v in gel.SEUILS.items() if k.startswith("F2")}},
        "essais": {"mention": MENTION_ESSAIS, "lignes": essais,
                   "lecture": ("Le meilleur résultat d'entraînement n'est pas celui du plus fort poids : atténuer le "
                               "poids des positifs (≈ 10 au lieu de ≈ 100) a fait passer le macro-F1 de 0,506 à 0,625. "
                               "Le modèle retenu combine deux familles : Transformer là où il retrouve plus de clauses, "
                               "TF-IDF pour la résiliation.")},
        "meilleur": ("Durée et responsabilité : Legal-BERT small, poids des positifs ≈ 10, 3 époques, seuils 0,27 et 0,34. "
                     "Résiliation : TF-IDF + régression logistique, seuil 0,54. Confidentialité : Legal-BERT small, seuil 0,95."),
        "lecture": ["Le rappel par annotation tient au test (0,809 → 0,794) : l'outil retrouve environ 8 clauses sur 10.",
                    "La précision baisse (0,50 → 0,34 à 0,44) : environ 6 détections sur 10 sont à écarter à la relecture.",
                    "L'ordre des méthodes est le même sur la validation et le test : modèle retenu ≥ TF-IDF ≫ mots-clés, BM25.",
                    "La résiliation reste la famille la plus faible (58 % des clauses retrouvées)."],
        "limites": ["Une seule graine d'entraînement : la variabilité d'un entraînement à l'autre n'est pas mesurée.",
                    "Contamination possible du préentraînement de Legal-BERT par des contrats EDGAR.",
                    "Confidentialité réglée sur des NDA (ContractNLI), appliquée à des contrats commerciaux."],
    }


def _f3(m: dict) -> dict:
    regle = m.get(("F3-alertes", "regle-v1-predictions-47-paires"), {})
    paires, alertes = int(regle.get("paires", 47)), int(regle.get("alertes", 41))
    annotations = etat_annotations("f3_paires", ("annotations_Sara-hjd.csv", "annotations_ILyas394.csv", "reference.csv"))
    return {
        "cle": "F3", "nom": "Points à vérifier entre clauses", "etat": "En cours (expérimental)", "experimental": True,
        "role": ("Signaler, entre deux clauses d'un même contrat, un point à vérifier (par exemple une durée et un "
                 "préavis qui ne s'accordent pas), sans jamais affirmer qu'il y a une contradiction."),
        "exemple": ("« Durée de 2 ans » et « résiliation sans motif avec 30 jours de préavis » : l'outil propose de "
                    "vérifier la paire ; c'est l'analyste qui juge."),
        "referentiel": [{"tableau": "A", "ligne": "Détection d'anomalies"}, {"tableau": "B", "ligne": "NLP discriminatif (3 étiquettes)"}],
        "analogie": ("Une incohérence est un événement rare que l'on veut signaler : c'est une détection d'anomalies. Le "
                     "référentiel demande précision, rappel et F1 sur des annotations, le taux de fausses alertes, et un "
                     "raisonnement sur le seuil et le coût des erreurs. Aucun jeu public n'existe : la référence doit être "
                     "construite par deux annotateurs, et leur accord (kappa de Cohen) dit si la tâche est bien définie."),
        "unite": "Paire de deux segments d'un même contrat (validation).",
        "avertissement": ("Aucune qualité n'est mesurée tant que les annotations de Sara et d'Ilyas ne sont pas faites. "
                          "Les chiffres ci-dessous décrivent seulement la fréquence des alertes."),
        "metriques": [
            metrique("Kappa de Cohen (accord Sara – Ilyas)", "a_faire",
                     "Accord entre deux annotateurs, corrigé de l'accord dû au hasard (1 = parfait, 0 = hasard).",
                     "Sans accord suffisant, aucune référence fiable : on ne peut pas évaluer les alertes.", "haut"),
            metrique("Précision des alertes", "a_faire", "Parmi les alertes, part jugées « potentiellement incompatibles ».",
                     "Mesure le coût des fausses alertes pour l'analyste.", "haut", principale=True),
            metrique("Rappel des alertes", "a_faire", "Parmi les paires jugées incompatibles, part signalées.",
                     "Une incohérence manquée est l'erreur la plus coûteuse.", "haut"),
            metrique("F1 des alertes", "a_faire", "Moyenne harmonique de la précision et du rappel.",
                     "Comparé à la référence triviale « toujours alerter » (D-018).", "haut"),
            metrique("Taux de fausses alertes", "a_faire", "Part des paires compatibles signalées à tort.",
                     "Demandé par le référentiel pour la détection d'anomalies.", "bas"),
            metrique("Taux d'alerte (descriptif)", "mesuree", "Part des paires signalées par la règle.",
                     "Seul chiffre disponible avant l'annotation : il décrit la règle, il ne mesure pas sa qualité."),
            metrique("AP / PR-AUC", "non_pertinente", "Aire sous la courbe précision-rappel.",
                     "La règle v1 répond oui / non, sans score continu : il n'y a pas de courbe à tracer."),
        ],
        "analyses": [
            analyse("Seuil", "mesuree", "Règle v1 figée avant toute annotation (commit daté) : R1 NLI ≥ 0,5, R2 délais différents, R3 formule d'exception."),
            analyse("Coût des erreurs", "mesuree", "Une fausse alerte coûte une relecture ; une incohérence manquée peut coûter cher : "
                    "d'où « en cas de doute, signaler un point à vérifier »."),
            analyse("Événements rares, scénarios représentatifs", "mesuree",
                    "47 paires en 4 types de tension, choisies grâce aux annotations CUAD (indépendamment de tout modèle), "
                    "12 par type au plus."),
            analyse("Précision, rappel, F1 sur annotations", "a_faire", "Après l'annotation indépendante, le kappa et le consensus."),
        ],
        "resultats": {"paires": paires, "alertes": alertes, "toujours_alerter": paires, "r3_seule": 27, "r1": 0,
                      "annotations": annotations, "source": "docs/analyses/f3_alertes_v1_predictions.csv ; MLflow F3-alertes"},
        "essais": {"mention": MENTION_ESSAIS, "lignes": [], "lecture": (
            "Aucun modèle n'est entraîné pour F3. La règle v1 a été figée avant les annotations ; le NLI de F4 ne se "
            "transfère pas aux paires de clauses (R1 ne se déclenche jamais) : c'est le risque n° 1 prévu par le cahier "
            "des charges, dont le plan de repli s'applique (étude expérimentale, mesurée honnêtement).")},
        "meilleur": "Pas encore de résultat de qualité : la règle v1 sert de référence, non modifiée.",
        "lecture": [f"La règle v1 signale {alertes} paires sur {paires} ({round(100 * alertes / paires)} %), contre {paires} sur "
                    f"{paires} pour « toujours alerter » : elle est très peu sélective.",
                    "La formule d'exception (R3) déclenche à elle seule 27 alertes : elle est présente presque partout."],
        "limites": ["47 paires : un petit jeu, suffisant pour une étude, pas pour une conclusion statistique.",
                    "Une règle v2 ne pourra pas être réglée sur ces mêmes paires (il faudra un nouveau lot annoté)."],
    }


def _f4(m: dict, q: dict, val: dict, test: dict) -> dict:
    majo = m.get(("F4-nli", "baseline-majoritaire"), {})
    modele = m.get(("F4-nli", "legal-bert-small-paires"), {})
    elargi = m.get(("F4-nli", "legal-bert-small-paires-seuils-elargis"), {})
    cal = m.get(("calibration", "platt-2plis-validation-dev"), {})
    par_classe = []
    for cle, nom in (("macro_f1", "macro-F1"), ("exactitude", "Exactitude"), ("f1_Entailment", "F1 « implique »"),
                     ("f1_NotMentioned", "F1 « non mentionné »"), ("f1_Contradiction", "F1 « contredit »")):
        par_classe.append({"mesure": nom, "validation": val["contractnli"]["f4"]["etiquettes"].get(cle),
                           "test": test["contractnli"]["f4"]["etiquettes"].get(cle),
                           "baseline_dev": majo.get(f"dev_{cle}")})
    evidences = {jeu: d["contractnli"]["f4"]["evidences"] for jeu, d in (("validation", val), ("test", test))}
    return {
        "cle": "F4", "nom": "Hypothèse (NLI)", "etat": "Terminé (figé, évalué sur le test)",
        "role": ("Dire si le contrat implique, contredit ou ne mentionne pas une hypothèse, en citant les phrases "
                 "d'évidence ; « non mentionné » sert d'abstention."),
        "exemple": "« Certaines obligations survivent à la fin du contrat » → implique, avec la phrase du contrat qui le dit.",
        "referentiel": [{"tableau": "A", "ligne": "Classification multiclasse"}, {"tableau": "B", "ligne": "NLP discriminatif"}],
        "analogie": ("Trois classes (implique, contredit, non mentionné), moins déséquilibrées qu'en F2 : l'exactitude a "
                     "un sens, mais on la lit avec le macro-F1 car la contradiction est rare. Les phrases citées sont "
                     "évaluées à part, comme une précision des citations."),
        "unite": f"Couple (accord, hypothèse) : {test['contractnli']['f4']['couples']} couples au test ; phrase pour les évidences.",
        "metriques": [
            metrique("Macro-F1", "mesuree", "Moyenne simple des F1 des trois classes.",
                     "Chaque classe compte autant, même la contradiction (rare) ; mesure de l'article ContractNLI.",
                     "haut", principale=True),
            metrique("Exactitude", "mesuree", "Part des couples bien classés.",
                     "Pertinente ici (pas de classe à 97 %), lue avec le macro-F1.", "haut"),
            metrique("F1 par classe", "mesuree", "F1 de chacune des trois classes.",
                     "Montre où le modèle se trompe : la contradiction.", "haut"),
            metrique("Évidences : précision, rappel, F1", "mesuree",
                     "Phrases citées comparées aux phrases d'évidence annotées.",
                     "Équivalent de la « précision des citations » : la réponse doit être justifiée par le bon passage.", "haut"),
            metrique("Intervalle de confiance à 95 %", "mesuree", "Bootstrap par document (1 000 tirages).",
                     "Incertitude demandée par le référentiel."),
            metrique("Calibration : ECE et Brier", "mesuree", "Honnêteté de la certitude affichée.",
                     "La certitude est affichée dans l'interface (D-030).", "bas"),
            metrique("Balanced accuracy, ROC-AUC", "remplacee", "Mesures globales de séparation des classes.",
                     "Remplacées par le F1 par classe : la décision passe par un seuil d'abstention (0,85), et le F1 par "
                     "classe montre directement la faiblesse sur la contradiction."),
        ],
        "analyses": [
            analyse("Matrice de confusion", "non_mesuree",
                    "Non enregistrée par l'évaluation finale (seulement les F1 par classe) ; rien n'est relancé sur le test."),
            analyse("Résultats par classe", "mesuree", "F1 des trois classes, validation et test."),
            analyse("Seuil choisi sur la validation", "mesuree",
                    f"Seuil du document {gel.SEUILS['F4 seuil document']} et des évidences {gel.SEUILS['F4 seuil évidence']}, réglés sur le dev."),
            analyse("Courbes de perte et de métrique", "mesuree", "Perte d'entraînement et macro-F1 de validation par époque (MLflow)."),
            analyse("Critère du checkpoint", "mesuree", "Nombre d'époques fixé d'avance (2) ; seuils réglés sur le dev."),
            analyse("Comparaison à une baseline", "mesuree", "Classe majoritaire par hypothèse (dev)."),
        ],
        "resultats": {"indicateurs": [i for i in q.get("indicateurs", []) if i["fonction"] == "F4"], "par_classe": par_classe,
                      "evidences": evidences, "calibration": [c for c in q.get("calibration", []) if c["modele"].startswith("F4")],
                      "courbes": [c for c in q.get("courbes", []) if c["modele"].startswith("F4")]},
        "essais": {"mention": MENTION_ESSAIS, "lignes": [
            essai("dev ContractNLI", "Classe majoritaire par hypothèse (baseline)",
                  {"macro-F1": majo.get("dev_macro_f1"), "exactitude": majo.get("dev_exactitude")},
                  "Baseline déjà forte : beaucoup d'hypothèses ont presque toujours la même réponse."),
            essai("dev ContractNLI", "Legal-BERT small sur paires (hypothèse, phrase)",
                  {"macro-F1": modele.get("dev_macro_f1"), "exactitude": modele.get("dev_exactitude")},
                  "+10 points d'exactitude, +8 points de macro-F1.", retenu=True),
            essai("dev ContractNLI", "… même modèle, grilles de seuils élargies jusqu'à 0,999",
                  {"macro-F1": elargi.get("dev_macro_f1"), "exactitude": elargi.get("dev_exactitude")},
                  "Mêmes seuils retenus : pas d'effet de bord de la grille."),
            essai("dev ContractNLI", "Calibration de Platt (document), brut → calibré",
                  {"ECE brute": cal.get("F4_NLI__document__ece_brut"), "ECE calibrée": cal.get("F4_NLI__document__ece_calibre")},
                  "Le gain de calibration le plus fort du projet.", retenu=True),
        ], "lecture": "Le Transformer bat la classe majoritaire sur les trois classes ; la contradiction reste la plus difficile."},
        "meilleur": "Legal-BERT small entraîné sur des paires (hypothèse, phrase), 2 époques ; seuils 0,85 (document) et 0,95 (évidences).",
        "lecture": ["Macro-F1 identique sur la validation et le test (0,717 → 0,716) : le résultat tient sur des documents jamais vus.",
                    "La contradiction reste difficile (F1 0,545 au test) : c'est souvent une exception « sauf si… ».",
                    "Environ 2 phrases citées sur 3 sont justes ; 6 vraies évidences sur 10 sont citées."],
        "limites": ["Accords de confidentialité seulement (ContractNLI) ; l'hypothèse doit ressembler à celles du jeu.",
                    "Phrases vues une par une : une contradiction qui combine deux phrases peut échapper au modèle."],
    }


def _f5(m: dict, q: dict, val: dict, test: dict) -> dict:
    r = "F5-questions-reponses"

    def rag(nom: str) -> dict:
        d = m.get((r, nom), {})
        return {"exactitude équilibrée": d.get("exactitude_equilibree"),
                "réponses fausses / données": d.get("reponses_fausses_sur_reponses_donnees"), "taux de réponse": d.get("taux_de_reponse")}
    seuil_train = m.get((r, "seuil-abstention-rag-train-hybride_bm25-critereA"), {})
    essais = [
        essai("validation (20 questions)", "qwen3-vl:8b « thinking » (réflexion obligatoire)", rag("rag-qwen3-vl:8b-echantillon20"),
              "Indicatif : trop peu de questions ; 82 s par question et 1 sortie sur 4 illisible → abandonné."),
        essai("validation", "qwen3-vl:8b-instruct, recherche hybride PostgreSQL, sans vérification NLI",
              rag("rag-qwen3-vl:8b-instruct-echantillon200"), "Répond beaucoup (51 %), mais 70 % de ses réponses sont fausses."),
        essai("validation", "… avec vérification NLI", rag("rag-qwen3-vl:8b-instruct-verification-nli-echantillon200"),
              "La vérification NLI écarte des réponses non étayées."),
        essai("validation", "qwen3-vl:8b-instruct, recherche hybride BM25, sans vérification NLI",
              rag("rag-qwen3-vl:8b-instruct-hybride_bm25-echantillon200"), "Vrai BM25 dans l'hybride (D-024)."),
        essai("validation", "… avec vérification NLI au seuil 0,85", rag("rag-qwen3-vl:8b-instruct-verification-nli0.85-hybride_bm25-echantillon200"),
              "Configuration retenue (D-022, D-025) : moins de réponses, mais plus sûres.", retenu=True),
        essai("validation", "… avec le corpus explicatif ajouté aux passages, avec NLI 0,85",
              rag("rag-qwen3-vl:8b-instruct-verification-nli0.85-hybride_bm25-explicatif-echantillon200"),
              "Pas de gain mesuré : le corpus explicatif reste un mode à part (D-027)."),
        essai("train (réglage)", "Seuil NLI 0,85 choisi par la courbe couverture / erreur (critère A)",
              {"exactitude équilibrée": seuil_train.get("exactitude_equilibree"), "couverture": seuil_train.get("couverture"),
               "erreur": seuil_train.get("erreur")}, "Réglé sur le train, puis vérifié sur la validation (D-025).", retenu=True),
        essai("validation", "Extractif (similarité cosinus, seuil 0,71) — baseline", rag("extractif-hybride_bm25-echantillon200"),
              "La similarité seule ne sait pas quand s'abstenir."),
    ]
    recherche = {jeu: d["f5"]["recherche"] for jeu, d in (("validation", val), ("test", test))}
    reponses = {jeu: d["f5"]["reponses"] for jeu, d in (("validation", val), ("test", test))}
    fidelite = {jeu: d["f5"]["reponses"].get("fidelite_elements_critiques") for jeu, d in (("validation", val), ("test", test))}
    return {
        "cle": "F5", "nom": "Questions : recherche et réponse citée (RAG)", "etat": "Terminé (figé, évalué sur le test)",
        "role": ("Répondre à une question sur le contrat en citant exactement un passage, ou s'abstenir s'il n'y a pas de "
                 "réponse fiable. Deux étapes : chercher les passages, puis rédiger et vérifier la réponse."),
        "exemple": ("« Quelle est la durée du contrat ? » → 5 passages trouvés, réponse en une phrase, citation copiée mot pour "
                    "mot et vérifiée ; sinon : « pas de réponse fiable »."),
        "referentiel": [{"tableau": "B", "ligne": "RAG : recherche documentaire"}, {"tableau": "B", "ligne": "RAG : réponse générée"},
                        {"tableau": "B", "ligne": "LLM / chatbot / agent"}],
        "analogie": ("Le référentiel demande d'évaluer séparément la recherche (les bons passages sont-ils trouvés ?) et la "
                     "génération (la réponse est-elle juste, citée, étayée, et l'abstention correcte ?), de comparer une "
                     "configuration de référence et la solution sur les mêmes questions, et de préciser modèle et prompt. "
                     "C'est exactement notre découpage : recherche hybride d'un côté, réponse vérifiée ou abstention de l'autre."),
        "unite": (f"Question posée à un contrat : {test['f5']['questions_avec_reponse']} questions avec réponse pour la recherche ; "
                  f"{test['f5']['reponses']['questions']} questions (dont {test['f5']['reponses']['avec_reponse']} avec réponse) pour la réponse, au test."),
        "metriques": [
            metrique("Rappel@k (k = 1, 3, 5, 10) — le Hit@k du référentiel", "mesuree",
                     "Part des questions dont au moins un passage annoté figure dans les k premiers résultats.",
                     "Au sens du référentiel, c'est un Hit@k. k = 5 est fixé d'avance car le LLM lit 5 passages : le "
                     "rappel@5 borne ce qu'il peut trouver.", "haut", principale=True),
            metrique("MRR (rang réciproque moyen)", "mesuree", "Moyenne de 1 / rang du premier bon passage.",
                     "Compte pour l'extractif, qui ne cite qu'un passage.", "haut"),
            metrique("Precision@k, nDCG@k", "non_pertinente", "Part de bons passages parmi les k ; gain pondéré par le rang.",
                     "Une question CUAD a le plus souvent un seul passage annoté : Precision@5 plafonnerait à 0,2 et le "
                     "nDCG n'apporterait rien de plus que le MRR."),
            metrique("Exactitude équilibrée", "mesuree",
                     "Moyenne de « bonnes réponses » (questions avec réponse) et « bonnes abstentions » (questions sans réponse).",
                     "Deux questions sur trois n'ont pas de réponse : « toujours s'abstenir » obtient 0,675 d'exactitude "
                     "simple, mais 0,5 d'exactitude équilibrée.", "haut", principale=True),
            metrique("Taux d'abstention correcte", "mesuree", "Part des questions sans réponse où l'outil s'abstient.",
                     "Exigence du projet : s'abstenir plutôt qu'inventer.", "haut"),
            metrique("Exactitude de la réponse (bonnes réponses)", "mesuree",
                     "Part des questions avec réponse où le passage cité est un passage annoté.",
                     "Mesure stricte : un passage voisin, pertinent mais non annoté, compte comme faux.", "haut"),
            metrique("Taux de réponses non étayées (réponses fausses / réponses données)", "mesuree",
                     "Parmi les réponses données, part qui ne citent pas un passage annoté.",
                     "C'est le risque principal d'un RAG ; l'interface présente les réponses comme des pistes à vérifier.", "bas"),
            metrique("Précision des citations", "mesuree",
                     "Chaque citation est cherchée mot pour mot dans le contrat ; sinon, abstention.",
                     "100 % des citations affichées existent dans le texte, par construction (contrôle, pas statistique)."),
            metrique("Faithfulness (fidélité)", "remplacee",
                     "Les affirmations de la réponse sont-elles soutenues par les passages cités ?",
                     "Remplacée par une fidélité automatique par règle : les éléments critiques (chiffres, durées, montants) "
                     "de la réponse doivent figurer dans les passages cités. Pas de juge LLM. Contrôle humain d'un "
                     "sous-ensemble : à faire (data/annotations/f5_fidelite).", "haut"),
            metrique("Response relevancy (pertinence de la réponse)", "non_mesuree", "La réponse répond-elle à la question posée ?",
                     "Demande un juge ou des annotateurs ; prévue avec les 25 questions humaines."),
            metrique("Latence p50 / p95", "apres_coup", "Temps de réponse médian et au 95e centile, par question.",
                     "Demandée par le chapitre 7 (section 7.7). " + MENTION_APRES_COUP, "bas"),
            metrique("Coût", "mesuree", "Coût d'inférence par question.", "0 € : tout tourne en local (Ollama), règle absolue n° 4.", "bas"),
        ],
        "analyses": [
            analyse("Jeu de questions indépendant (30 à 50, dont sans réponse)", "a_faire",
                    "Mesure actuelle : 200 questions CUAD par jeu (avec et sans réponse). Les 25 questions rédigées par Sara et "
                    "Ilyas (dont 8 sans réponse) restent à écrire (data/annotations/f5_questions)."),
            analyse("Cas sans réponse dans le corpus", "mesuree",
                    f"{test['f5']['reponses']['questions'] - test['f5']['reponses']['avec_reponse']} questions sans réponse sur 200 au test."),
            analyse("Cas multi-documents et ambigus", "non_mesuree",
                    "L'outil répond sur un contrat à la fois ; les questions ambiguës sont prévues dans les 25 questions humaines."),
            analyse("Référence et solution sur les mêmes questions", "mesuree",
                    "Extractif (référence) et RAG + vérification NLI sur les mêmes 200 questions ; RAG sans NLI sur la validation."),
            analyse("Enregistrer passages, réponses, citations, temps", "mesuree",
                    "Fichiers de réponses de l'évaluation finale ; dans l'application, table des exécutions (F7)."),
            analyse("Évaluer recherche et génération séparément", "mesuree", "Rappel@k et MRR d'un côté ; réponses et abstentions de l'autre."),
            analyse("Effet du top-k, des embeddings, du chunking, du reranking", "mesuree",
                    "k de 1 à 10 ; 5 méthodes de recherche (mots, BM25, embeddings, deux hybrides) ; chunking testé en F1. "
                    "Pas de reranking (non essayé)."),
            analyse("Préciser modèle et prompt", "mesuree",
                    f"{gel.PARAMETRES_RAG['llm']} (Ollama {gel.PARAMETRES_RAG['llm_identifiant_ollama']}), température "
                    f"{config.LLM_TEMPERATURE}, top_p {config.LLM_TOP_P}, top_k {config.LLM_TOP_K}, graine 0 ; prompt ci-dessous."),
            analyse("LLM sans recherche (baseline suggérée)", "non_pertinente",
                    "Un LLM sans passages ne peut pas citer sa source : contraire à la règle absolue n° 1 (traçabilité)."),
            analyse("Juge LLM documenté", "non_pertinente", "Aucun juge LLM : toutes les mesures sont calculées sur des annotations ou par règle."),
        ],
        "resultats": {"indicateurs": [i for i in q.get("indicateurs", []) if i["fonction"] == "F5"], "recherche": recherche,
                      "reponses": reponses, "fidelite": fidelite,
                      "latence": {"validation": latence_et_issues("val"), "test": latence_et_issues("test")},
                      "prompt": CONSIGNES, "parametres": {**gel.PARAMETRES_RAG, "seuil_nli": gel.SEUILS["F5 vérification NLI"],
                                                          "seuil_extractif": gel.SEUILS["F5 extractif (similarité)"]}},
        "essais": {"mention": MENTION_ESSAIS, "lignes": essais, "lecture": (
            "Le meilleur réglage n'est pas celui qui répond le plus : sans vérification NLI, le RAG répond à la moitié des "
            "questions mais se trompe 2 fois sur 3. La vérification NLI au seuil 0,85 réduit les réponses non étayées, "
            "au prix de moins de réponses : c'est le compromis voulu par le projet (s'abstenir plutôt qu'inventer).")},
        "meilleur": ("Recherche hybride BM25 + embeddings (bge-small, fusion RRF), 5 passages ; qwen3-vl:8b-instruct ; "
                     "citation vérifiée mot pour mot puis vérification NLI au seuil 0,85."),
        "lecture": ["Recherche : l'hybride BM25 + embeddings est la meilleure méthode sur les deux jeux (rappel@5 0,602 → 0,618).",
                    "Réponse : le RAG vérifié bat l'extractif (exactitude équilibrée 0,607 contre 0,505 au test) et s'abstient "
                    "correctement 87 fois sur 100.",
                    "Mais 55 % des réponses données citent un passage non annoté : les réponses restent des pistes à vérifier."],
        "limites": ["Questions CUAD génériques (une par catégorie), pas des questions d'utilisateurs ; 25 questions humaines à faire.",
                    "Mesure stricte : un passage pertinent mais non annoté compte comme faux.",
                    "Un seul passage de mesure par jeu (graine 0) ; latence mesurée sur un seul Mac, sans charge concurrente."],
    }


def _f6(latence: dict | None) -> dict:
    rag = (f"p50 {latence['p50_s']} s · p95 {latence['p95_s']} s".replace(".", ",") if latence else "—")
    return {
        "cle": "F6", "nom": "Interface analyste", "etat": "Terminé",
        "role": ("Rendre l'outil utilisable : importer un PDF, voir les clauses surlignées, poser des questions, tester une "
                 "hypothèse, comparer deux versions, relire et exporter, avec trois rôles (analyste, relecteur, administrateur)."),
        "exemple": "L'analyste importe un contrat, ouvre « Clauses », clique sur une clause : la page s'ouvre au bon endroit, surlignée.",
        "referentiel": [{"tableau": "C", "ligne": "Application / tableau de bord"}],
        "analogie": ("Ici, on ne mesure plus un modèle mais une application. Le référentiel C demande un jeu de scénarios avec "
                     "résultat attendu, résultat observé, statut et preuve, le taux de tests réussis et le temps de réponse."),
        "unite": "Scénario de test (automatique ou de recette).",
        "metriques": [
            metrique("Taux de tests fonctionnels réussis", "mesuree",
                     "Tests automatiques réussis / tests lancés (pytest pour l'API, Playwright pour l'interface).",
                     "Preuve reproductible que chaque exigence fonctionne, y compris les droits de chaque rôle.", "haut", principale=True),
            metrique("Temps de réponse", "mesuree", "Durée des actions principales (import, question, hypothèse).",
                     "L'outil doit rester utilisable en local, sans GPU dédié.", "bas"),
            metrique("Exactitude des calculs affichés", "mesuree",
                     "Les chiffres du tableau de bord sont relus dans les fichiers de résultats, pas recalculés.",
                     "Évite tout écart entre le rapport et l'application."),
            metrique("Taux d'erreurs", "non_mesuree", "Part des requêtes en erreur en usage réel.",
                     "Pas de journal d'erreurs agrégé ; les cas d'erreur (401, 403, 404, 429) sont couverts par les tests."),
            metrique("Tests d'usage", "non_mesuree", "Observation d'utilisateurs réels.",
                     "Non réalisés : pas d'utilisateurs externes pendant le PFA."),
        ],
        "analyses": [
            analyse("Scénarios avec résultat attendu, observé, statut, preuve", "mesuree",
                    "Recette du critère n° 1 sur 3 contrats inédits (corpus personnel EDGAR, D-034) ; comparaison V1/V2."),
        ],
        "resultats": {"tests": TESTS, "recette": [
            {"contrat": "n° 1 Krispy Kreme / BakeMark (distribution)", "familles": "4 familles", "non_tracables": 0,
             "verdict": "Atteint ; surlignage peu lisible (gros blocs) ; meilleure « résiliation » erronée"},
            {"contrat": "n° 4 QT Imaging / NXC, V1", "familles": "4 familles", "non_tracables": 0,
             "verdict": "Critère atteint : durée, résiliation, confidentialité surlignées distinctement page 8"},
            {"contrat": "n° 5 QT Imaging / NXC, V2", "familles": "4 familles", "non_tracables": 0,
             "verdict": "Atteint ; comparaison V1/V2 : vrais changements trouvés, avec beaucoup de bruit"},
        ], "temps": [
            {"action": "Importer un PDF de 9 pages (lecture, segments, vecteurs, clauses, contrôle)", "valeur": "≈ 10 à 11 s"},
            {"action": "Question, mode extractif", "valeur": "< 1 s"},
            {"action": "Question, mode RAG, 200 questions du test (calculée après coup, D-037)", "valeur": rag},
        ], "sources": ["docs/analyses/recette_corpus_personnel.md", "docs/AUDIT_CONFORMITE_2026-11-25.md"]},
        "essais": {"mention": MENTION_ESSAIS, "lignes": [], "lecture": (
            "Pas d'entraînement : l'interface a été choisie parmi 3 directions visuelles maquettées (D-035, direction A).")},
        "meilleur": "Direction A (sobre et institutionnelle), 9 écrans, surlignage interactif, trois rôles (D-035, D-036).",
        "lecture": ["Tous les tests automatiques passent, dont un test qui échoue si une route de l'API n'exige pas de rôle.",
                    "Sur 3 contrats jamais vus, les 4 familles sont retrouvées et surlignées, sans clause non traçable."],
        "limites": ["Prototype local, non déployé ; pas de tests d'usage avec des utilisateurs réels.",
                    "La lisibilité du surlignage dépend de la mise en page du PDF."],
    }


def _f7(direct: dict | None) -> dict:
    return {
        "cle": "F7", "nom": "Traçabilité", "etat": "Terminé",
        "role": ("Chaque résultat renvoie à un segment (page, début, fin), et chaque exécution (question, hypothèse, alertes, "
                 "export, revue) est enregistrée avec les versions figées des modèles et l'auteur."),
        "exemple": "Une réponse citée garde son passage, sa page, ses positions, la version du gel D-031 et le compte qui l'a demandée.",
        "referentiel": [{"tableau": "C", "ligne": "Application (exactitude, taux d'erreurs)"}],
        "analogie": ("La traçabilité n'est pas un modèle : c'est une exigence que l'on vérifie comme un calcul d'application, "
                     "avec un compteur d'erreurs qui doit valoir 0."),
        "unite": "Segment, résultat, exécution, décision de revue.",
        "metriques": [
            metrique("Segments non traçables", "mesuree", "Segments dont le texte ne correspond pas à leurs positions ou à leur page.",
                     "Règle absolue n° 1.", "bas", principale=True),
            metrique("Exécutions tracées avec la version du gel", "mesuree",
                     "Part des exécutions enregistrées avec les versions des modèles et des seuils.",
                     "Permet de rejouer et d'expliquer chaque résultat.", "haut"),
            metrique("Résultats rattachés à un segment", "mesuree",
                     "Chaque résultat enregistré pointe vers un segment (contrainte de la base).",
                     "100 % par construction : la base refuse un résultat sans segment.", "haut"),
        ],
        "analyses": [analyse("Preuve", "mesuree", "Vérification en direct (contrats importés) et contrôle complet de toute la base, daté.")],
        "resultats": {"direct": direct, "complet": CONTROLE_COMPLET},
        "essais": {"mention": MENTION_ESSAIS, "lignes": [], "lecture": "Pas d'entraînement : exigence vérifiée par des tests et en SQL."},
        "meilleur": "Contrôle en SQL après chaque import ; tables d'exécutions et de décisions de revue en ajout seul.",
        "lecture": ["0 segment non traçable sur toute la base.", "Toutes les exécutions portent la version du gel D-031."],
        "limites": ["Le contrôle complet prend environ 60 s : il est daté, et seul le contrôle des contrats importés est refait en direct."],
    }


def fonctionnalites(connexion: psycopg.Connection | None) -> dict:
    """Fiches F1 à F7 et vue d'ensemble, pour la section « Fonctionnalités et métriques » (D-037).

    Args:
        connexion: Connexion à la base (``None`` : pas de vérification en direct de F7).

    Returns:
        ``{disponible, mentions, statuts, vue_ensemble, fiches}`` ; ``disponible`` est faux si les résultats de
        l'évaluation finale manquent (fichiers locaux, non versionnés).
    """
    val, test = _json("evaluation_finale_val.json"), _json("evaluation_finale_test.json")
    if val is None or test is None:
        return {"disponible": False, "message": "Résultats absents de data/processed/ (fichiers locaux non versionnés)."}
    q = tableau_de_bord.qualite()
    m = metriques_mlflow()
    direct = tracabilite_en_direct(connexion) if connexion is not None else None
    fiches = [_f1(m), _f2(m, q), _f3(m), _f4(m, q, val, test), _f5(m, q, val, test), _f6(latence_et_issues("test")), _f7(direct)]
    f2v, f2t = val["f2"]["systemes"], test["f2"]["systemes"]
    lat, lat_val = latence_et_issues("test"), latence_et_issues("val")
    def b(nom: str, valeur: float | str | None) -> dict:
        return {"nom": nom, "valeur": valeur}
    vue = [
        {"cle": "F1", "mesure": "Alignement exact des annotations (train)", "baselines": [b("espaces seuls", "70,7 %")],
         "validation": "98,3 %", "test": None},
        {"cle": "F2", "mesure": "Rappel par annotation (macro, 3 familles)",
         "baselines": [b("TF-IDF", f2t["TF-IDF"]["macro"]["rappel_annotation"]), b("mots-clés", f2t["mots-clés"]["macro"]["rappel_annotation"]),
                       b("BM25", f2t["BM25"]["macro"]["rappel_annotation"])],
         "validation": f2v["retenu (D-012)"]["macro"]["rappel_annotation"], "test": f2t["retenu (D-012)"]["macro"]["rappel_annotation"]},
        {"cle": "F2", "mesure": "F1 de la confidentialité (ContractNLI)",
         "baselines": [b("mots-clés", test["contractnli"]["confidentialite"]["mots-clés"]["f1"])],
         "validation": val["contractnli"]["confidentialite"]["retenu (seuil 0,95)"]["f1"],
         "test": test["contractnli"]["confidentialite"]["retenu (seuil 0,95)"]["f1"]},
        {"cle": "F3", "mesure": "Alertes de la règle v1 (descriptif, pas une qualité)", "baselines": [b("toujours alerter", "47 / 47")],
         "validation": "41 / 47", "test": None},
        {"cle": "F4", "mesure": "Macro-F1", "baselines": [b("classe majoritaire (dev)", m.get(("F4-nli", "baseline-majoritaire"), {}).get("dev_macro_f1"))],
         "validation": val["contractnli"]["f4"]["etiquettes"]["macro_f1"], "test": test["contractnli"]["f4"]["etiquettes"]["macro_f1"]},
        {"cle": "F5", "mesure": "Rappel@5 de la recherche",
         "baselines": [b("texte intégral PostgreSQL", test["f5"]["recherche"]["mots : texte intégral PostgreSQL (ts_rank_cd)"]["rappel@5"])],
         "validation": val["f5"]["recherche"]["hybride : BM25 + embeddings"]["rappel@5"],
         "test": test["f5"]["recherche"]["hybride : BM25 + embeddings"]["rappel@5"]},
        {"cle": "F5", "mesure": "Exactitude équilibrée de la réponse",
         "baselines": [b("extractif", test["f5"]["reponses"]["extractif (seuil 0,71)"]["exactitude equilibree"])],
         "validation": val["f5"]["reponses"]["RAG + vérification NLI 0,85"]["exactitude equilibree"],
         "test": test["f5"]["reponses"]["RAG + vérification NLI 0,85"]["exactitude equilibree"]},
        {"cle": "F5", "mesure": "Latence p50 / p95 du RAG (calculée après coup)", "baselines": [],
         "validation": f"{lat_val['p50_s']} s / {lat_val['p95_s']} s".replace(".", ",") if lat_val else None,
         "test": f"{lat['p50_s']} s / {lat['p95_s']} s".replace(".", ",") if lat else None},
        {"cle": "F6", "mesure": "Tests automatiques réussis", "baselines": [],
         "validation": f"pytest {TESTS['pytest']} ; Playwright {TESTS['playwright']}", "test": None},
        {"cle": "F7", "mesure": "Segments non traçables (toute la base)", "baselines": [],
         "validation": f"{CONTROLE_COMPLET['non_tracables']} sur {CONTROLE_COMPLET['segments']:,}".replace(",", "\u202f"), "test": None},
    ]
    for f in fiches:
        f["compte_statuts"] = dict(Counter(x["statut"] for x in f["metriques"] + f["analyses"]))
    return {"disponible": True, "mention_test": tableau_de_bord.MENTION_TEST, "mention_apres_coup": MENTION_APRES_COUP,
            "regle": REGLE_D037, "referentiel": REFERENTIEL, "statuts": STATUTS, "vue_ensemble": vue, "fiches": fiches,
            "gel": test.get("gel"), "signature_test": test.get("signature")}
