"""API FastAPI de ContractGuardian (F6).

Lancement, depuis la racine du projet, avec le .venv, la base démarrée et Ollama lancé :

    PYTHONPATH=src .venv/bin/python -m uvicorn cg.api.app:app --port 8000

Documentation interactive : http://127.0.0.1:8000/docs. Chaque réponse contient un
``avertissement`` (pas d'avis juridique) ; chaque citation porte sa page et ses positions.
"""

from collections.abc import Iterator

import psycopg
from fastapi import Depends, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from cg import config, gel
from cg.api.services import AVERTISSEMENT, COULEURS_FAMILLES, LIMITES, Services
from cg.stockage.connexion import connecter

app = FastAPI(title="ContractGuardian", version="0.1.0",
              description="Aide à la lecture de contrats commerciaux en anglais. " + AVERTISSEMENT)
# L'interface React tourne en développement sur le port 5173.
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_methods=["*"], allow_headers=["*"])
_services = Services()


def services() -> Services:
    """Services partagés (remplaçables dans les tests)."""
    return _services


def connexion() -> Iterator[psycopg.Connection]:
    """Une connexion à la base par requête."""
    with connecter() as c:
        yield c


def _contrat_ou_404(s: Services, c: psycopg.Connection, contrat_id: int) -> dict:
    contrat = s.contrat(c, contrat_id)
    if contrat is None:
        raise HTTPException(status_code=404, detail="Contrat introuvable.")
    return contrat


class Question(BaseModel):
    """Question posée sur un contrat."""

    question: str = Field(min_length=3, max_length=500)
    mode: str = Field(default="extractif", pattern="^(rag|extractif)$")  # D-022 : extractif par défaut


class Revue(BaseModel):
    """Statut de revue humaine d'une clause, d'une alerte ou d'une réponse (F6)."""

    cible: str = Field(pattern="^(clause|alerte|reponse)$")
    cle: str = Field(min_length=1, max_length=60)
    statut: str = Field(pattern="^(a_verifier|verifie|rejete)$")
    note: str | None = Field(default=None, max_length=1000)


class Hypothese(BaseModel):
    """Hypothèse à confronter au contrat (F4)."""

    hypothese: str = Field(min_length=3, max_length=500)


@app.get("/sante")
def sante(c: psycopg.Connection = Depends(connexion)) -> dict:
    """État de l'application : base joignable, modèle de langage, limites, modèles figés (D-031)."""
    with c.cursor() as cur:
        cur.execute("SELECT 1")
    return {"statut": "ok", "llm": config.LLM_MODELE, "avertissement": AVERTISSEMENT, "limites": list(LIMITES),
            "gel": gel.VERSION_GEL, "modeles": gel.verifier_modeles(), "couleurs_familles": COULEURS_FAMILLES}


@app.get("/contrats")
def contrats(s: Services = Depends(services), c: psycopg.Connection = Depends(connexion)) -> dict:
    """Contrats importés."""
    return {"contrats": s.lister_contrats(c), "avertissement": AVERTISSEMENT}


@app.post("/contrats")
async def importer(fichier: UploadFile = File(...), s: Services = Depends(services),
                   c: psycopg.Connection = Depends(connexion)) -> dict:
    """Importe un contrat PDF : extraction, segments avec pages, vecteurs, clauses (F1, F2, F5)."""
    if not (fichier.filename or "").lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Seuls les fichiers PDF sont acceptés.")
    resume = s.importer_pdf(c, await fichier.read(), fichier.filename)
    return {**resume, "avertissement": AVERTISSEMENT}


@app.get("/contrats/{contrat_id}/clauses")
def clauses(contrat_id: int, s: Services = Depends(services), c: psycopg.Connection = Depends(connexion)) -> dict:
    """Clauses détectées (F2), chacune avec sa citation exacte, sa page et ses positions."""
    contrat = _contrat_ou_404(s, c, contrat_id)
    return {"contrat": contrat, "clauses": s.clauses(c, contrat_id), "avertissement": AVERTISSEMENT}


@app.post("/contrats/{contrat_id}/questions")
def questions(contrat_id: int, q: Question, s: Services = Depends(services),
              c: psycopg.Connection = Depends(connexion)) -> dict:
    """Réponse citant exactement le contrat, ou abstention (F5)."""
    _contrat_ou_404(s, c, contrat_id)
    return {**s.repondre(c, contrat_id, q.question, q.mode), "avertissement": AVERTISSEMENT}


@app.post("/explications")
def explications(q: Question, s: Services = Depends(services), c: psycopg.Connection = Depends(connexion)) -> dict:
    """Mode « Expliquer un terme » (D-027) : corpus explicatif seul, avec attribution ; information générale."""
    return {**s.expliquer(c, q.question), "avertissement": AVERTISSEMENT}


@app.get("/contrats/{contrat_id}/alertes")
def alertes(contrat_id: int, s: Services = Depends(services), c: psycopg.Connection = Depends(connexion)) -> dict:
    """Points à vérifier entre clauses (F3) — **expérimental** (D-018)."""
    _contrat_ou_404(s, c, contrat_id)
    return {"experimental": True, "alertes": s.alertes(c, contrat_id),
            "note": "Fonctionnalité expérimentale : la règle v1 signale beaucoup de paires ; "
                    "chaque alerte est un point à relire, jamais une contradiction établie.",
            "avertissement": AVERTISSEMENT}


@app.post("/contrats/{contrat_id}/nli")
def nli(contrat_id: int, h: Hypothese, s: Services = Depends(services), c: psycopg.Connection = Depends(connexion)) -> dict:
    """Le contrat implique-t-il, contredit-il ou ignore-t-il l'hypothèse ? (F4, conçu pour les NDA)."""
    _contrat_ou_404(s, c, contrat_id)
    return {**s.nli_hypothese(c, contrat_id, h.hypothese),
            "note": "Modèle entraîné sur des accords de confidentialité (ContractNLI).",
            "avertissement": AVERTISSEMENT}


# --- Séance 4 : PDF surligné, revues, traçabilité, rapports (aucun modèle modifié, D-031) -------------

@app.get("/contrats/{contrat_id}/pages/{numero}/image")
def image_page(contrat_id: int, numero: int, familles: str = Query(default=""), segment: int | None = None,
               s: Services = Depends(services), c: psycopg.Connection = Depends(connexion)) -> Response:
    """Page du PDF en image, clauses des familles demandées surlignées (couleur par famille) (F6)."""
    _contrat_ou_404(s, c, contrat_id)
    image = s.image_page(c, contrat_id, numero, [f for f in familles.split(",") if f], segment)
    if image is None:
        raise HTTPException(status_code=404, detail="PDF d'origine indisponible ou page inexistante.")
    return Response(content=image, media_type="image/png")


@app.post("/contrats/{contrat_id}/revues")
def definir_revue(contrat_id: int, r: Revue, s: Services = Depends(services),
                  c: psycopg.Connection = Depends(connexion)) -> dict:
    """Marque une clause, une alerte ou une réponse « à vérifier », « vérifiée » ou « rejetée » (statut conservé)."""
    _contrat_ou_404(s, c, contrat_id)
    return s.definir_revue(c, contrat_id, r.cible, r.cle, r.statut, r.note)


@app.get("/contrats/{contrat_id}/revues")
def revues(contrat_id: int, s: Services = Depends(services), c: psycopg.Connection = Depends(connexion)) -> dict:
    """Statuts de revue du contrat."""
    _contrat_ou_404(s, c, contrat_id)
    return {"revues": s.revues(c, contrat_id)}


@app.get("/contrats/{contrat_id}/executions")
def executions(contrat_id: int, s: Services = Depends(services), c: psycopg.Connection = Depends(connexion)) -> dict:
    """Historique des questions, hypothèses et alertes du contrat (F7)."""
    _contrat_ou_404(s, c, contrat_id)
    return {"executions": s.executions(c, contrat_id)}


@app.get("/executions/{execution_id}")
def execution(execution_id: int, s: Services = Depends(services), c: psycopg.Connection = Depends(connexion)) -> dict:
    """Trace complète d'une réponse ou d'une alerte : versions des modèles, paramètres, passages récupérés (F7)."""
    trace = s.execution(c, execution_id)
    if trace is None:
        raise HTTPException(status_code=404, detail="Exécution introuvable.")
    return trace


@app.get("/contrats/{contrat_id}/rapport.json")
def rapport_json(contrat_id: int, s: Services = Depends(services), c: psycopg.Connection = Depends(connexion)) -> Response:
    """Rapport complet au format JSON (téléchargement)."""
    _contrat_ou_404(s, c, contrat_id)
    import json
    contenu = json.dumps(s.rapport(c, contrat_id), ensure_ascii=False, indent=2, default=str)
    return Response(content=contenu, media_type="application/json",
                    headers={"Content-Disposition": f'attachment; filename="rapport_contrat_{contrat_id}.json"'})


@app.get("/contrats/{contrat_id}/rapport.pdf")
def rapport_pdf(contrat_id: int, s: Services = Depends(services), c: psycopg.Connection = Depends(connexion)) -> Response:
    """Rapport complet au format PDF (téléchargement)."""
    _contrat_ou_404(s, c, contrat_id)
    return Response(content=s.rapport_pdf(c, contrat_id), media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="rapport_contrat_{contrat_id}.pdf"'})


@app.get("/comparaisons")
def comparaison(v1: int, v2: int, s: Services = Depends(services), c: psycopg.Connection = Depends(connexion)) -> dict:
    """Comparaison de deux versions d'un contrat : passages ajoutés, supprimés, modifiés (CDC 360, D-021)."""
    _contrat_ou_404(s, c, v1)
    _contrat_ou_404(s, c, v2)
    return {**s.comparer_versions(c, v1, v2), "avertissement": AVERTISSEMENT}


@app.get("/contrats/{contrat_id}/pages")
def pages(contrat_id: int, s: Services = Depends(services), c: psycopg.Connection = Depends(connexion)) -> dict:
    """Pages du contrat : dimensions et statut d'extraction (affichage du PDF et du surlignage)."""
    contrat = _contrat_ou_404(s, c, contrat_id)
    return {"contrat": contrat, "pages": s.pages(c, contrat_id)}


@app.get("/contrats/{contrat_id}/segments/{segment_id}")
def segment(contrat_id: int, segment_id: int, s: Services = Depends(services), c: psycopg.Connection = Depends(connexion)) -> dict:
    """Provenance d'un segment (affichage : encadrer un passage cité dans la page)."""
    _contrat_ou_404(s, c, contrat_id)
    resultat = s.segment(c, contrat_id, segment_id)
    if resultat is None:
        raise HTTPException(status_code=404, detail="Segment introuvable dans ce contrat.")
    return resultat
