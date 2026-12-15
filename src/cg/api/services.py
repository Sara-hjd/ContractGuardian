"""Logique de l'application (F6) : importer un contrat, extraire les clauses, répondre, alerter.

Place dans le projet : l'API (``app.py``) n'est qu'une façade HTTP ; tout le travail est ici, et
réutilise les modules de F1 à F5. Les modèles lourds sont chargés à la première utilisation.
Chaque sortie référence ses segments avec page et positions (règle 1).

Séance 4 (aucun modèle ni seuil modifié, gel D-031) : PDF conservé et pages surlignées par famille,
revues humaines (« à vérifier »), traçabilité de chaque exécution (F7), rapport JSON et PDF.
"""

import io
import itertools
import json
import shutil
import tempfile
import time
from dataclasses import asdict
from functools import cached_property
from pathlib import Path

import numpy as np
import psycopg
import pymupdf

from cg import config, gel
from cg.calibration import certitude
from cg.comparison.alertes import decider_alerte
from cg.extraction.pipeline import ExtracteurClauses
from cg.ingestion.metadonnees import enregistrer_metadonnees, lire_metadonnees
from cg.ingestion.pdf import extraire_pdf, segmenter_pdf
from cg.explicatif.recherche import rechercher_explicatif
from cg.recherche.embeddings import Encodeur, vers_pgvector
from cg.recherche.extractive import repondre
from cg.recherche.graphe import MENTION_EXPLICATION, construire_graphe, construire_graphe_explication
from cg.recherche.hybride import rechercher
from cg.recherche.llm import discuter
from cg.recherche.verification_nli import SEUIL_NLI_RAG, creer_verificateur
from cg.stockage.depot import compter_segments_non_tracables, empreinte_fichier, enregistrer_document

AVERTISSEMENT = ("ContractGuardian est une aide à la lecture : il ne donne pas d'avis juridique. "
                 "Vérifiez toujours le passage cité dans le contrat.")
SEUIL_EXTRACTIF = 0.71               # D-017 (réglé sur le train, critère équilibré)
SEUILS_NLI = (0.85, 0.95)            # D-014 (document, évidence), réglés sur le dev de ContractNLI
PAIRES_FAMILLES = [("durée", "résiliation"), ("responsabilité", "responsabilité"),
                   ("résiliation", "résiliation"), ("durée", "durée")]
MAX_PAIRES_ALERTES = 30
# Limites affichées dans l'interface et les rapports (cahier des charges, sections 7 et 15).
LIMITES: tuple[str, ...] = (
    "Contrats commerciaux rédigés en anglais ; lecture d'ensemble du droit commercial général, sans droit national particulier.",
    "Aide à la lecture : aucun avis juridique, aucune qualification de légalité, aucune note de risque.",
    "Modèles appris sur des contrats publics américains (CUAD, ContractNLI) : un autre type de contrat peut être moins bien lu.",
    "Pages scannées (sans texte) non lues : elles sont signalées, pas analysées (pas d'OCR).",
    "Alertes expérimentales : chaque alerte est un point à relire, jamais une contradiction établie.",
    "La certitude affichée est une estimation calibrée sur des données de validation, pas une garantie.",
    "Comparaison V1/V2 : le seuil de similarité (0,6) qui distingue « modifié » de « supprimé + ajouté » est fixé à la main, non évalué.",
)
DOSSIER_IMPORTS = config.RACINE / "data" / "imports"
COULEURS_FAMILLES: dict[str, tuple[float, float, float]] = {
    "durée": (0.17, 0.35, 0.76), "résiliation": (0.80, 0.33, 0.10),
    "responsabilité": (0.56, 0.27, 0.68), "confidentialité": (0.15, 0.60, 0.35),
}


def titre_libre(connexion: psycopg.Connection, titre: str) -> str:
    """Titre unique dans la base : ajoute « (import 2) », « (import 3) »… si le titre existe déjà.

    Args:
        connexion: Connexion à la base.
        titre: Titre souhaité (nom du fichier sans extension).

    Returns:
        Un titre qui n'existe pas encore (la table ``contrats`` impose des titres uniques).
    """
    candidat, n = titre, 1
    with connexion.cursor() as c:
        while True:
            c.execute("SELECT 1 FROM contrats WHERE titre = %s", (candidat,))
            if c.fetchone() is None:
                return candidat
            n += 1
            candidat = f"{titre} (import {n})"


def _passages(trouves: list) -> list[dict]:
    """Passages récupérés par la recherche, pour la traçabilité (sans leur texte, déjà en base)."""
    return [{"segment_id": r.segment_id, "page": r.page, "debut": r.debut, "fin": r.fin,
             "rang_mots": r.rang_mots, "rang_sens": r.rang_sens, "similarite": round(r.similarite, 4),
             "score_rrf": round(r.score_rrf, 5)} for r in trouves]


def _arrondi(valeur: float | None) -> float | None:
    """Arrondit une certitude à 2 décimales (``None`` si aucun calibreur n'est disponible)."""
    return None if valeur is None else round(valeur, 2)


class Services:
    """Opérations de l'application sur la base, avec chargement paresseux des modèles."""

    @cached_property
    def extracteur(self) -> ExtracteurClauses:
        return ExtracteurClauses()

    @cached_property
    def encodeur(self) -> Encodeur:
        return Encodeur()

    @cached_property
    def nli(self):
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        from cg.extraction.transformer import choisir_appareil
        chemin = config.RACINE / "models" / "f4-nli-legal-bert-small"
        appareil = choisir_appareil()
        return (AutoTokenizer.from_pretrained(chemin),
                AutoModelForSequenceClassification.from_pretrained(chemin).to(appareil), appareil)

    # --- Contrats -----------------------------------------------------------------------------------
    def lister_contrats(self, connexion: psycopg.Connection, utilisateur_id: int, equipe: bool) -> list[dict]:
        """Contrats importés visibles par un compte (les contrats CUAD de la base sont exclus).

        Args:
            connexion: Connexion à la base.
            utilisateur_id: Compte qui demande.
            equipe: Vrai pour un relecteur (tous les contrats de l'équipe), faux pour un analyste (les siens).

        Returns:
            Les contrats, du plus récent au plus ancien, avec leur propriétaire et le nombre de clauses par famille.
        """
        with connexion.cursor() as c:
            c.execute("""SELECT c.id, c.titre, c.nb_pages, c.importe_le, c.proprietaire_id, u.nom
                         FROM contrats c JOIN utilisateurs u ON u.id = c.proprietaire_id
                         WHERE c.source = 'import' AND c.mode_extraction NOT LIKE 'test%%'
                           AND (%s OR c.proprietaire_id = %s) ORDER BY c.id DESC""", (equipe, utilisateur_id))
            contrats = [{"id": i, "titre": t, "nb_pages": n, "importe_le": d.isoformat(), "clauses": {},
                         "proprietaire_id": pid, "proprietaire": pnom}
                        for i, t, n, d, pid, pnom in c.fetchall()]
            # Affichage (séance 7) : nombre de clauses détectées par famille, pour les cartes de contrat.
            c.execute("""SELECT s.contrat_id, r.etiquette, count(*) FROM resultats r JOIN segments s ON s.id = r.segment_id
                         WHERE r.tache = 'extraction' AND s.contrat_id = ANY(%s) GROUP BY 1, 2""",
                      ([x["id"] for x in contrats],))
            par_id = {x["id"]: x for x in contrats}
            for cid, famille, n in c.fetchall():
                par_id[cid]["clauses"][famille] = n
            return contrats

    def segment(self, connexion: psycopg.Connection, contrat_id: int, segment_id: int) -> dict | None:
        """Provenance d'un segment (page, positions, section, rectangles), pour encadrer un passage cité."""
        with connexion.cursor() as c:
            c.execute("""SELECT id, page, debut, fin, section, rectangles FROM segments WHERE id = %s AND contrat_id = %s""",
                      (segment_id, contrat_id))
            ligne = c.fetchone()
        return None if ligne is None else dict(zip(("segment_id", "page", "debut", "fin", "section", "rectangles"), ligne))

    def pages(self, connexion: psycopg.Connection, contrat_id: int) -> list[dict]:
        """Pages d'un contrat : dimensions (points PDF) et statut d'extraction (D-028), pour l'affichage."""
        with connexion.cursor() as c:
            c.execute("""SELECT numero, largeur, hauteur, statut_extraction FROM pages
                         WHERE contrat_id = %s ORDER BY numero""", (contrat_id,))
            return [{"numero": n, "largeur": l, "hauteur": h, "statut_extraction": s} for n, l, h, s in c.fetchall()]

    def importer_pdf(self, connexion: psycopg.Connection, contenu: bytes, nom_fichier: str,
                     proprietaire_id: int | None = None) -> dict:
        """Extrait, segmente, enregistre, indexe et étiquette un PDF importé.

        Args:
            connexion: Connexion à la base.
            contenu: Octets du fichier PDF.
            nom_fichier: Nom d'origine du fichier.
            proprietaire_id: Compte qui importe (D-036) : il devient propriétaire du contrat.

        Returns:
            Un résumé : identifiant, pages, pages sans texte, segments, clauses détectées, traçabilité.
        """
        with tempfile.TemporaryDirectory() as dossier:
            chemin = Path(dossier) / nom_fichier
            chemin.write_bytes(contenu)
            titre = titre_libre(connexion, Path(nom_fichier).stem)
            document = extraire_pdf(chemin, titre, mode="blocs")
            segments = segmenter_pdf(document)
            contrat_id = enregistrer_document(connexion, document, segments, "import",
                                              f"pymupdf-{pymupdf.VersionBind}/blocs", chemin)
            # D-028 : statut des pages, section et rectangles des segments.
            enregistrer_metadonnees(connexion, contrat_id, lire_metadonnees(chemin, document.texte))
            # Le PDF est conservé (jamais commité) pour l'afficher et le surligner.
            DOSSIER_IMPORTS.mkdir(parents=True, exist_ok=True)
            cible = DOSSIER_IMPORTS / f"{empreinte_fichier(chemin)}.pdf"
            shutil.copyfile(chemin, cible)
            with connexion.cursor() as c:
                c.execute("UPDATE contrats SET chemin_pdf = %s, proprietaire_id = %s WHERE id = %s",
                          (str(cible.relative_to(config.RACINE)), proprietaire_id, contrat_id))
        pages_vides = [p.numero for p in document.pages if not document.texte[p.debut:p.fin].strip()]
        with connexion.cursor() as c:
            c.execute("SELECT id, texte FROM segments WHERE contrat_id = %s ORDER BY debut", (contrat_id,))
            lignes = c.fetchall()
        textes = [t for _, t in lignes]
        vecteurs = self.encodeur.encoder(textes)
        detections = self.extracteur.detecter(textes)
        with connexion.transaction(), connexion.cursor() as c:
            c.executemany("UPDATE segments SET embedding = %s::vector WHERE id = %s",
                          [(vers_pgvector(v), i) for (i, _), v in zip(lignes, vecteurs)])
            c.executemany("""INSERT INTO resultats (segment_id, tache, etiquette, score, modele)
                             VALUES (%s, 'extraction', %s, %s, %s)""",
                          [(lignes[d.indice][0], d.famille, d.score, d.modele) for d in detections])
        return {"id": contrat_id, "titre": titre, "nb_pages": len(document.pages), "pages_sans_texte": pages_vides,
                "segments": len(segments), "clauses_detectees": len(detections),
                "segments_non_tracables": compter_segments_non_tracables(connexion, contrat_id)}

    def contrat(self, connexion: psycopg.Connection, contrat_id: int) -> dict | None:
        """Informations d'un contrat, ou ``None`` s'il n'existe pas."""
        with connexion.cursor() as c:
            c.execute("""SELECT c.id, c.titre, c.nb_pages, c.importe_le, c.chemin_pdf, c.proprietaire_id, u.nom
                         FROM contrats c LEFT JOIN utilisateurs u ON u.id = c.proprietaire_id WHERE c.id = %s""",
                      (contrat_id,))
            ligne = c.fetchone()
        if ligne is None:
            return None
        return {"id": ligne[0], "titre": ligne[1], "nb_pages": ligne[2], "importe_le": ligne[3].isoformat(),
                "pdf_disponible": bool(ligne[4]) and (config.RACINE / ligne[4]).exists(),
                "proprietaire_id": ligne[5], "proprietaire": ligne[6]}

    # --- F2 : clauses -------------------------------------------------------------------------------
    def clauses(self, connexion: psycopg.Connection, contrat_id: int) -> list[dict]:
        """Clauses détectées, avec la citation exacte du segment et sa provenance."""
        with connexion.cursor() as c:
            c.execute("""SELECT r.etiquette, r.score, r.modele, s.id, s.page, s.debut, s.fin, s.texte,
                                s.section, s.statut_extraction, s.rectangles, r.id
                         FROM resultats r JOIN segments s ON s.id = r.segment_id
                         WHERE s.contrat_id = %s AND r.tache = 'extraction'
                         ORDER BY r.etiquette, s.debut""", (contrat_id,))
            # D-028 : section, statut d'extraction et rectangles [page, x0, y0, x1, y1] pour le surlignage.
            # D-030 : « certitude » = score calibré (affichage seulement ; la décision reste sur le score brut).
            return [{"famille": f, "score": round(sc, 3), "certitude": _arrondi(certitude(f"F2 {f}", sc)),
                     "modele": m, "segment_id": sid, "page": p,
                     "debut": d, "fin": fi, "citation": t, "section": sec, "statut_extraction": st,
                     "rectangles": rect, "resultat_id": rid}
                    for f, sc, m, sid, p, d, fi, t, sec, st, rect, rid in c.fetchall()]

    # --- F5 : questions -----------------------------------------------------------------------------
    def repondre(self, connexion: psycopg.Connection, contrat_id: int, question: str, mode: str,
                 par: int | None = None) -> dict:
        """Réponse avec citations vérifiées (``rag``) ou segment cité (``extractif``), ou abstention."""
        debut = time.perf_counter()
        if mode == "extractif":
            trouves = rechercher(connexion, self.encodeur, contrat_id, question, 10)
            rep = repondre(trouves, SEUIL_EXTRACTIF)
            if rep.abstention:
                sortie = {"abstention": True, "raison": "aucun passage assez proche de la question", "citations": []}
            else:
                r = rep.citation
                sortie = {"abstention": False, "reponse": None, "citations": [
                    {"segment_id": r.segment_id, "page": r.page, "debut": r.debut, "fin": r.fin, "extrait": r.texte}]}
            sortie["trace_id"] = self._tracer(connexion, contrat_id, "question_extractif", {"question": question},
                                              _passages(trouves), sortie, debut, par)
            return sortie
        # D-022 : vérification mot pour mot puis vérification NLI (le passage cité doit impliquer la réponse).
        # D-027 : « Question sur le contrat » = RAG sur le contrat seul (la meilleure configuration
        # mesurée) ; le corpus explicatif a son propre mode (``expliquer``).
        graphe = construire_graphe(lambda q: rechercher(connexion, self.encodeur, contrat_id, q, 5), discuter,
                                   creer_verificateur(*self.nli))
        etat = graphe.invoke({"question": question})
        resultat = etat["resultat"]
        sortie = {"abstention": resultat.abstention, "raison": resultat.raison, "reponse": resultat.reponse or None,
                  "citations": [asdict(c) for c in resultat.citations], "modele": config.LLM_MODELE,
                  "verification": f"citations mot pour mot + NLI (seuil {SEUIL_NLI_RAG})",
                  # D-022 : la réponse générée reste à vérifier par le lecteur (61 % de réponses non
                  # confirmées par l'annotation sur la validation).
                  "a_verifier": not resultat.abstention}
        sortie["trace_id"] = self._tracer(connexion, contrat_id, "question_rag", {"question": question},
                                          _passages(etat.get("passages", [])), sortie, debut, par)
        return sortie

    # --- F3 : alertes (expérimental) ----------------------------------------------------------------
    def alertes(self, connexion: psycopg.Connection, contrat_id: int, par: int | None = None) -> list[dict]:
        """Points à vérifier entre clauses détectées (règle v1, D-018) : fonctionnalité expérimentale."""
        from cg.nli.modele import probas_paires
        from cg.nli.paires import INDICE, Paire
        debut = time.perf_counter()
        clauses = self.clauses(connexion, contrat_id)
        paires = []
        for fa, fb in PAIRES_FAMILLES:
            for a, b in itertools.product([c for c in clauses if c["famille"] == fa], [c for c in clauses if c["famille"] == fb]):
                if a["segment_id"] < b["segment_id"] or (fa != fb and a["segment_id"] != b["segment_id"]):
                    paires.append((a, b))
        paires = paires[:MAX_PAIRES_ALERTES]
        if not paires:
            self._tracer(connexion, contrat_id, "alertes", {"paires_evaluees": 0}, [], {"alertes": []}, debut, par)
            return []
        tokeniseur, modele, appareil = self.nli
        jeux = [Paire("", "f3", 0, a["citation"], b["citation"], 0) for a, b in paires] + \
               [Paire("", "f3", 0, b["citation"], a["citation"], 0) for a, b in paires]
        p = probas_paires(modele, tokeniseur, jeux, appareil, 256)[:, INDICE["Contradiction"]]
        sortie = []
        for k, (a, b) in enumerate(paires):
            d = decider_alerte(a["citation"], b["citation"], float(max(p[k], p[len(paires) + k])))
            if d.alerte:
                champs = ("famille", "segment_id", "page", "debut", "fin", "citation")
                sortie.append({"cle": f"{a['segment_id']}-{b['segment_id']}", "raisons": list(d.raisons),
                               "p_contradiction": round(d.p_contradiction, 3),
                               "clause_a": {k2: a[k2] for k2 in champs}, "clause_b": {k2: b[k2] for k2 in champs}})
        self._tracer(connexion, contrat_id, "alertes", {"paires_evaluees": len(paires), "regle": "v1 (D-018)"},
                     [{"segment_a": a["segment_id"], "segment_b": b["segment_id"]} for a, b in paires],
                     {"alertes": [s["cle"] for s in sortie]}, debut, par)
        return sortie

    def expliquer(self, connexion: psycopg.Connection, question: str, par: int | None = None) -> dict:
        """Mode « Expliquer un terme » (D-027) : réponse tirée du corpus explicatif seul, avec attribution."""
        debut = time.perf_counter()
        graphe = construire_graphe_explication(lambda q: rechercher_explicatif(connexion, self.encodeur, q, 3), discuter)
        etat = graphe.invoke({"question": question})
        resultat = etat["resultat"]
        sortie = {"abstention": resultat.abstention, "raison": resultat.raison, "reponse": resultat.reponse or None,
                  "explications": [asdict(e) for e in resultat.explications], "modele": config.LLM_MODELE,
                  "verification": "extraits vérifiés mot pour mot dans les documents explicatifs",
                  "mention": MENTION_EXPLICATION}
        passages = [{"segment_explicatif": e.segment_id, "source": e.source, "page": e.page, "section": e.section,
                     "debut": e.debut, "fin": e.fin, "score_rrf": round(e.score_rrf, 5)} for e in etat.get("explicatifs", [])]
        sortie["trace_id"] = self._tracer(connexion, None, "explication", {"question": question}, passages, sortie, debut, par)
        return sortie

    # --- F4 : NLI -----------------------------------------------------------------------------------
    def nli_hypothese(self, connexion: psycopg.Connection, contrat_id: int, hypothese: str,
                      par: int | None = None) -> dict:
        """Implication / contradiction / non mentionné, avec les segments d'évidence (D-014)."""
        from cg.nli.modele import decider, probas_paires
        from cg.nli.paires import Paire
        with connexion.cursor() as c:
            c.execute("SELECT id, page, debut, fin, texte FROM segments WHERE contrat_id = %s ORDER BY debut", (contrat_id,))
            segments = c.fetchall()
        debut = time.perf_counter()
        tokeniseur, modele, appareil = self.nli
        probas = probas_paires(modele, tokeniseur, [Paire("", "h", i, hypothese, s[4], 0) for i, s in enumerate(segments)],
                               appareil, 128)
        d = decider(probas, *SEUILS_NLI)
        sortie = {"etiquette": d.etiquette, "score": round(d.score, 3),
                  "certitude": _arrondi(certitude("F4 NLI (document)", d.score)) if d.etiquette != "NotMentioned" else None,
                  "evidences": [
            {"segment_id": segments[i][0], "page": segments[i][1], "debut": segments[i][2], "fin": segments[i][3],
             "citation": segments[i][4]} for i in d.evidences]}
        # Passages récupérés : les 5 phrases les plus probables pour chaque classe (pas tout le contrat).
        meilleurs = sorted(set(np.argsort(-probas[:, 1])[:5]) | set(np.argsort(-probas[:, 2])[:5]))
        passages = [{"segment_id": segments[i][0], "page": segments[i][1], "debut": segments[i][2], "fin": segments[i][3],
                     "p_implique": round(float(probas[i, 1]), 4), "p_contredit": round(float(probas[i, 2]), 4)}
                    for i in meilleurs]
        sortie["trace_id"] = self._tracer(connexion, contrat_id, "nli", {"hypothese": hypothese}, passages, sortie, debut, par)
        return sortie

    # --- F7 : traçabilité ---------------------------------------------------------------------------
    def _tracer(self, connexion: psycopg.Connection, contrat_id: int | None, type_: str, entree: dict,
                passages: list[dict], resultat: dict, debut: float, par: int | None = None) -> int:
        """Enregistre une exécution : entrée, versions figées (D-031), passages récupérés, résultat, durée, compte.

        Returns:
            L'identifiant de l'exécution (renvoyé à l'utilisateur comme ``trace_id``).
        """
        with connexion.transaction(), connexion.cursor() as c:
            c.execute("""INSERT INTO executions (contrat_id, type, entree, versions, passages, resultat, duree_s,
                                                 utilisateur_id)
                         VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING id""",
                      (contrat_id, type_, json.dumps(entree, ensure_ascii=False), json.dumps(gel.description(), ensure_ascii=False),
                       json.dumps(passages, ensure_ascii=False), json.dumps(resultat, ensure_ascii=False, default=str),
                       round(time.perf_counter() - debut, 3), par))
            return int(c.fetchone()[0])

    def tracer_export(self, connexion: psycopg.Connection, contrat_id: int, format_: str, par: int) -> int:
        """Note un export de rapport (D-036) : format et compte seulement, jamais le contenu."""
        return self._tracer(connexion, contrat_id, "export", {"format": format_}, [], {}, time.perf_counter(), par)

    def executions(self, connexion: psycopg.Connection, contrat_id: int) -> list[dict]:
        """Historique des exécutions d'un contrat (questions, hypothèses, alertes), de la plus récente à la plus ancienne."""
        with connexion.cursor() as c:
            c.execute("""SELECT e.id, e.type, e.entree, e.resultat, e.duree_s, e.cree_le, u.nom FROM executions e
                         LEFT JOIN utilisateurs u ON u.id = e.utilisateur_id
                         WHERE e.contrat_id = %s ORDER BY e.id DESC""", (contrat_id,))
            return [{"id": i, "type": ty, "entree": e, "resultat": r, "duree_s": d, "cree_le": cr.isoformat(), "par": nom}
                    for i, ty, e, r, d, cr, nom in c.fetchall()]

    def execution(self, connexion: psycopg.Connection, execution_id: int) -> dict | None:
        """Trace complète d'une exécution (versions des modèles, paramètres, passages récupérés), ou ``None``."""
        with connexion.cursor() as c:
            c.execute("""SELECT id, contrat_id, type, entree, versions, passages, resultat, duree_s, cree_le, utilisateur_id
                         FROM executions WHERE id = %s""", (execution_id,))
            ligne = c.fetchone()
        if ligne is None:
            return None
        cles = ("id", "contrat_id", "type", "entree", "versions", "passages", "resultat", "duree_s", "cree_le",
                "utilisateur_id")
        trace = dict(zip(cles, ligne))
        trace["cree_le"] = trace["cree_le"].isoformat()
        return trace

    # --- F6 : revue humaine (« à vérifier ») --------------------------------------------------------
    def cle_du_contrat(self, connexion: psycopg.Connection, contrat_id: int, cible: str, cle: str) -> bool:
        """La clause, l'alerte ou la réponse visée appartient-elle bien à ce contrat ? (D-036)

        Sans ce contrôle, un compte pourrait changer le statut d'un élément d'un autre contrat en passant
        son identifiant avec le numéro de son propre contrat.

        Args:
            connexion: Connexion à la base.
            contrat_id: Contrat de la requête.
            cible: ``clause`` (clé = id du résultat), ``alerte`` (« segA-segB ») ou ``reponse`` (id d'exécution).
            cle: Identifiant de l'élément.

        Returns:
            Vrai si l'élément appartient au contrat.
        """
        with connexion.cursor() as c:
            if cible == "clause" and cle.isdigit():
                c.execute("""SELECT 1 FROM resultats r JOIN segments s ON s.id = r.segment_id
                             WHERE r.id = %s AND s.contrat_id = %s""", (int(cle), contrat_id))
            elif cible == "alerte" and all(x.isdigit() for x in cle.split("-")) and cle.count("-") == 1:
                a, b = (int(x) for x in cle.split("-"))
                c.execute("SELECT count(*) = 2 FROM segments WHERE id IN (%s, %s) AND contrat_id = %s AND %s <> %s",
                          (a, b, contrat_id, a, b))
                return bool(c.fetchone()[0])
            elif cible == "reponse" and cle.isdigit():
                c.execute("SELECT 1 FROM executions WHERE id = %s AND contrat_id = %s", (int(cle), contrat_id))
            else:
                return False
            return c.fetchone() is not None

    def definir_revue(self, connexion: psycopg.Connection, contrat_id: int, cible: str, cle: str, statut: str,
                      note: str | None = None, par: int | None = None) -> dict:
        """Enregistre le statut de revue d'une clause, d'une alerte ou d'une réponse, et trace le changement.

        Chaque changement de statut est ajouté à ``decisions_revue`` (qui, quand, ancien et nouveau statut) ;
        ``revues`` garde le statut courant (cahier des charges F6, D-036).

        Args:
            connexion: Connexion à la base.
            contrat_id: Contrat de l'élément.
            cible: ``clause``, ``alerte`` ou ``reponse``.
            cle: Identifiant de l'élément (vérifié par ``cle_du_contrat``).
            statut: ``a_verifier``, ``verifie`` ou ``rejete`` (droits vérifiés par l'API).
            note: Remarque libre.
            par: Compte qui décide.

        Returns:
            Le statut enregistré, l'ancien statut et la date.
        """
        with connexion.transaction(), connexion.cursor() as c:
            c.execute("SELECT statut FROM revues WHERE cible = %s AND cle = %s FOR UPDATE", (cible, cle))
            ancien = c.fetchone()
            ancien = ancien[0] if ancien else None
            c.execute("""INSERT INTO revues (contrat_id, cible, cle, statut, note, maj_par) VALUES (%s, %s, %s, %s, %s, %s)
                         ON CONFLICT (cible, cle) DO UPDATE SET statut = EXCLUDED.statut, note = EXCLUDED.note,
                                                               maj_par = EXCLUDED.maj_par, maj_le = now()
                         RETURNING maj_le""", (contrat_id, cible, cle, statut, note, par))
            maj = c.fetchone()[0]
            if ancien != statut or note:
                c.execute("""INSERT INTO decisions_revue (contrat_id, cible, cle, ancien_statut, nouveau_statut, note,
                                                          utilisateur_id, quand) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
                          (contrat_id, cible, cle, ancien, statut, note, par, maj))
        return {"cible": cible, "cle": cle, "statut": statut, "ancien_statut": ancien, "note": note,
                "maj_le": maj.isoformat()}

    def revues(self, connexion: psycopg.Connection, contrat_id: int) -> dict[str, dict]:
        """Statuts de revue d'un contrat : ``"cible:clé" -> {statut, note, maj_le, par}``."""
        with connexion.cursor() as c:
            c.execute("""SELECT r.cible, r.cle, r.statut, r.note, r.maj_le, u.nom FROM revues r
                         LEFT JOIN utilisateurs u ON u.id = r.maj_par WHERE r.contrat_id = %s""", (contrat_id,))
            return {f"{ci}:{cl}": {"statut": s, "note": n, "maj_le": m.isoformat(), "par": nom}
                    for ci, cl, s, n, m, nom in c.fetchall()}

    def historique_revues(self, connexion: psycopg.Connection, contrat_id: int) -> list[dict]:
        """Tous les changements de statut d'un contrat, du plus récent au plus ancien (qui, quand, avant, après)."""
        with connexion.cursor() as c:
            c.execute("""SELECT d.cible, d.cle, d.ancien_statut, d.nouveau_statut, d.note, u.nom, u.role, d.quand
                         FROM decisions_revue d JOIN utilisateurs u ON u.id = d.utilisateur_id
                         WHERE d.contrat_id = %s ORDER BY d.quand DESC, d.id DESC""", (contrat_id,))
            return [{"cible": ci, "cle": cl, "ancien_statut": a, "nouveau_statut": n, "note": no, "par": nom,
                     "role": role, "quand": q.isoformat()} for ci, cl, a, n, no, nom, role, q in c.fetchall()]

    # --- F6 : page du PDF surlignée par famille -----------------------------------------------------
    def image_page(self, connexion: psycopg.Connection, contrat_id: int, numero: int, familles: list[str],
                   segment_id: int | None = None, zoom: float = 1.5) -> bytes | None:
        """Image PNG d'une page du PDF, avec les clauses des familles demandées surlignées.

        Args:
            connexion: Connexion à la base.
            contrat_id: Contrat.
            numero: Numéro de page (à partir de 1).
            familles: Familles à surligner (couleur par famille, ``COULEURS_FAMILLES``).
            segment_id: Segment à encadrer en plus (par exemple une citation), s'il y en a un.
            zoom: Agrandissement du rendu.

        Returns:
            Les octets PNG, ou ``None`` si le PDF ou la page n'existent pas.
        """
        with connexion.cursor() as c:
            c.execute("SELECT chemin_pdf FROM contrats WHERE id = %s", (contrat_id,))
            ligne = c.fetchone()
            if not ligne or not ligne[0] or not (config.RACINE / ligne[0]).exists():
                return None
            c.execute("""SELECT r.etiquette, s.rectangles FROM resultats r JOIN segments s ON s.id = r.segment_id
                         WHERE s.contrat_id = %s AND r.tache = 'extraction' AND r.etiquette = ANY(%s)""",
                      (contrat_id, familles))
            clauses = c.fetchall()
            c.execute("SELECT rectangles FROM segments WHERE id = %s AND contrat_id = %s", (segment_id, contrat_id))
            cite = c.fetchone()
        with pymupdf.open(config.RACINE / ligne[0]) as document:
            if not 1 <= numero <= len(document):
                return None
            page = document[numero - 1]
            for famille, rectangles in clauses:
                for r in rectangles or []:
                    if r[0] == numero:
                        annotation = page.add_rect_annot(pymupdf.Rect(r[1:]))
                        annotation.set_colors(stroke=COULEURS_FAMILLES.get(famille), fill=COULEURS_FAMILLES.get(famille))
                        annotation.set_opacity(0.25)
                        annotation.update()
            for r in (cite[0] if cite else None) or []:
                if r[0] == numero:
                    annotation = page.add_rect_annot(pymupdf.Rect(r[1:]))
                    annotation.set_colors(stroke=(0.85, 0.1, 0.1))
                    annotation.set_border(width=2)
                    annotation.update()
            return page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), annots=True).tobytes("png")

    # --- F6 : rapport JSON et PDF -------------------------------------------------------------------
    def rapport(self, connexion: psycopg.Connection, contrat_id: int, par: int | None = None) -> dict:
        """Rapport complet : clauses, alertes, questions posées, statuts de revue, versions figées, limites."""
        from datetime import datetime, timezone
        revues = self.revues(connexion, contrat_id)
        clauses = self.clauses(connexion, contrat_id)
        for c in clauses:
            c["revue"] = revues.get(f"clause:{c['resultat_id']}", {}).get("statut")
            c.pop("rectangles", None)
        alertes = self.alertes(connexion, contrat_id, par)  # recalcul déterministe (modèles figés), tracé comme les autres
        for a in alertes:
            a["revue"] = revues.get(f"alerte:{a['cle']}", {}).get("statut")
        questions = [e for e in self.executions(connexion, contrat_id) if e["type"] != "alertes"]
        for q in questions:
            q["revue"] = revues.get(f"reponse:{q['id']}", {}).get("statut")
        return {"contrat": self.contrat(connexion, contrat_id), "genere_le": datetime.now(timezone.utc).isoformat(),
                "avertissement": AVERTISSEMENT, "limites": list(LIMITES), "versions": gel.description(),
                "clauses": clauses, "alertes": alertes, "questions": questions}

    def rapport_pdf(self, connexion: psycopg.Connection, contrat_id: int, par: int | None = None) -> bytes:
        """Le même rapport, mis en page en PDF (PyMuPDF), avec la provenance de chaque passage."""
        from html import escape
        r = self.rapport(connexion, contrat_id, par)
        statut = {"a_verifier": "à vérifier", "verifie": "vérifié", "rejete": "rejeté", None: "non revu"}
        morceaux = [f"<h1>ContractGuardian — rapport de lecture</h1><p><b>Contrat :</b> {escape(r['contrat']['titre'])}"
                    f" ({r['contrat']['nb_pages']} pages)<br/><b>Généré le :</b> {escape(r['genere_le'][:19])} UTC"
                    f"<br/><b>Modèles :</b> {escape(r['versions']['gel'])}</p>",
                    f"<p><b>{escape(r['avertissement'])}</b></p><h2>Limites</h2><ul>"
                    + "".join(f"<li>{escape(l)}</li>" for l in r["limites"]) + "</ul>",
                    "<h2>Clauses détectées</h2>"]
        for c in r["clauses"]:
            morceaux.append(f"<p><b>{escape(c['famille'])}</b> — page {c['page']}, positions {c['debut']}–{c['fin']}"
                            f"{' — section « ' + escape(c['section']) + ' »' if c.get('section') else ''} — score {c['score']}"
                            f"{', certitude ' + str(c['certitude']) if c.get('certitude') is not None else ''}"
                            f" — revue : {statut.get(c['revue'])}<br/><i>{escape(c['citation'][:600])}</i></p>")
        morceaux.append("<h2>Points à vérifier entre clauses (expérimental)</h2>")
        for a in r["alertes"] or []:
            morceaux.append(f"<p><b>{escape(', '.join(a['raisons']))}</b> — revue : {statut.get(a['revue'])}<br/>"
                            f"A (page {a['clause_a']['page']}) : <i>{escape(a['clause_a']['citation'][:400])}</i><br/>"
                            f"B (page {a['clause_b']['page']}) : <i>{escape(a['clause_b']['citation'][:400])}</i></p>")
        if not r["alertes"]:
            morceaux.append("<p>Aucun point signalé.</p>")
        morceaux.append("<h2>Questions posées</h2>")
        for q in r["questions"]:
            entree = q["entree"].get("question") or q["entree"].get("hypothese") or ""
            res = q["resultat"]
            reponse = "abstention" if res.get("abstention") else (res.get("reponse") or res.get("etiquette") or "passage cité")
            pages = sorted({c.get("page") for c in res.get("citations", []) + res.get("evidences", []) if c.get("page")})
            morceaux.append(f"<p><b>{escape(entree)}</b> ({escape(q['type'])}, trace n° {q['id']}) — revue : "
                            f"{statut.get(q['revue'])}<br/>{escape(str(reponse))}"
                            f"{' — pages citées : ' + ', '.join(map(str, pages)) if pages else ''}</p>")
        html = "".join(morceaux)
        tampon = io.BytesIO()
        histoire = pymupdf.Story(html=html, user_css="body{font-family:sans-serif;font-size:9pt} h1{font-size:15pt} h2{font-size:12pt}")
        ecrivain = pymupdf.DocumentWriter(tampon)
        zone = pymupdf.paper_rect("a4") + (40, 40, -40, -40)
        encore = True
        while encore:
            appareil = ecrivain.begin_page(pymupdf.paper_rect("a4"))
            encore, _ = histoire.place(zone)
            histoire.draw(appareil)
            ecrivain.end_page()
        ecrivain.close()
        return tampon.getvalue()

    # --- Comparaison de deux versions (CDC 360, préparée par précaution, D-021) ---------------------
    def comparer_versions(self, connexion: psycopg.Connection, v1_id: int, v2_id: int, par: int | None = None) -> dict:
        """Passages ajoutés, supprimés ou modifiés entre deux versions, avec les familles touchées.

        Args:
            connexion: Connexion à la base.
            v1_id: Contrat « version 1 ».
            v2_id: Contrat « version 2 ».

        Returns:
            Les changements (provenance dans chaque version), un résumé par famille et la trace.
        """
        from cg.comparison.versions import SegmentVersion, comparer
        debut = time.perf_counter()

        def segments(contrat_id: int) -> list[SegmentVersion]:
            with connexion.cursor() as c:
                c.execute("""SELECT s.id, s.page, s.debut, s.fin, s.texte,
                                    COALESCE(array_agg(r.etiquette) FILTER (WHERE r.etiquette IS NOT NULL), '{}')
                             FROM segments s LEFT JOIN resultats r ON r.segment_id = s.id AND r.tache = 'extraction'
                             WHERE s.contrat_id = %s GROUP BY s.id ORDER BY s.debut""", (contrat_id,))
                return [SegmentVersion(i, p, d, f, t, tuple(sorted(fam))) for i, p, d, f, t, fam in c.fetchall()]

        changements = comparer(segments(v1_id), segments(v2_id))

        def vers_dict(s):
            return None if s is None else {"segment_id": s.segment_id, "page": s.page, "debut": s.debut, "fin": s.fin,
                                           "citation": s.texte, "familles": list(s.familles)}
        sortie = [{"type": ch.type, "familles": list(ch.familles), "similarite": ch.similarite,
                   "mots_retires": ch.mots_retires, "mots_ajoutes": ch.mots_ajoutes,
                   "v1": vers_dict(ch.v1), "v2": vers_dict(ch.v2)} for ch in changements]
        resume: dict[str, dict[str, int]] = {}
        for ch in sortie:
            for f in ch["familles"] or ["hors des 4 familles"]:
                resume.setdefault(f, {"ajouté": 0, "supprimé": 0, "modifié": 0})[ch["type"]] += 1
        trace = self._tracer(connexion, v2_id, "comparaison", {"v1": v1_id, "v2": v2_id},
                             [], {"changements": len(sortie), "resume": resume}, debut, par)
        return {"v1": self.contrat(connexion, v1_id), "v2": self.contrat(connexion, v2_id), "resume": resume,
                "changements": sortie, "trace_id": trace,
                "note": "Changements de texte détectés automatiquement ; leur portée juridique n'est pas évaluée."}
