"""API FastAPI de ContractGuardian (F6).

Lancement, depuis la racine du projet, avec le .venv, la base démarrée et Ollama lancé :

    PYTHONPATH=src .venv/bin/python -m uvicorn cg.api.app:app --port 8000

Documentation interactive : http://127.0.0.1:8000/docs. Chaque réponse contient un
``avertissement`` (pas d'avis juridique) ; chaque citation porte sa page et ses positions.

D-036 : chaque route exige une session et un rôle (``exiger``), sauf ``/sante`` et ``/auth/connexion``.
Un contrat qui n'appartient pas au compte (analyste) ou à l'équipe (relecteur) répond **404**, pour ne pas
révéler son existence ; l'administrateur n'accède jamais au contenu des contrats.
"""

import psycopg
from fastapi import Depends, FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from cg import config, gel
from cg.api.admin import routeur as routeur_admin
from cg.api.securite import COOKIE_SECURISE, Utilisateur, connexion, exiger, maintenant, verifier_origine
from cg.api.services import AVERTISSEMENT, COULEURS_FAMILLES, LIMITES, Services
from cg.comptes import depot, droits, mots_de_passe
from cg.comptes.authentification import ConnexionRefusee, TropDeTentatives, connecter_compte
from cg.comptes.droits import ANALYSTE, RELECTEUR, ROLES
from cg.comptes.sessions import DUREE_MAX, NOM_COOKIE

app = FastAPI(title="ContractGuardian", version="0.1.0",
              description="Aide à la lecture de contrats commerciaux en anglais. " + AVERTISSEMENT)
# L'interface React tourne en développement sur le port 5173.
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_methods=["*"], allow_headers=["*"])
_services = Services()
app.include_router(routeur_admin)  # D-036 : tableau de bord, comptes, traces (administrateur)


def services() -> Services:
    """Services partagés (remplaçables dans les tests)."""
    return _services


LECTEUR = exiger(ANALYSTE, RELECTEUR)       # rôles qui lisent et analysent des contrats
TOUS = exiger(*ROLES)


def _contrat_ou_404(s: Services, c: psycopg.Connection, contrat_id: int, u: Utilisateur) -> dict:
    """Contrat accessible au compte, sinon 404 (même réponse qu'un contrat inexistant)."""
    contrat = s.contrat(c, contrat_id)
    if contrat is None or not droits.peut_lire_contrat(u.role, u.id, contrat.get("proprietaire_id")):
        raise HTTPException(status_code=404, detail="Contrat introuvable.")
    return contrat


class Identifiants(BaseModel):
    """Nom d'utilisateur et mot de passe tapés à la connexion."""

    nom: str = Field(min_length=1, max_length=40)
    mot_de_passe: str = Field(min_length=1, max_length=200)


class ChangementMotDePasse(BaseModel):
    """Changement de son propre mot de passe."""

    actuel: str = Field(min_length=1, max_length=200)
    nouveau: str = Field(min_length=1, max_length=200)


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
def sante(c: psycopg.Connection = Depends(connexion)) -> dict:  # publique : aucune donnée de contrat ni de compte
    """État de l'application : base joignable, modèle de langage, limites, modèles figés (D-031)."""
    with c.cursor() as cur:
        cur.execute("SELECT 1")
    return {"statut": "ok", "llm": config.LLM_MODELE, "avertissement": AVERTISSEMENT, "limites": list(LIMITES),
            "gel": gel.VERSION_GEL, "modeles": gel.verifier_modeles(), "couleurs_familles": COULEURS_FAMILLES}


# --- D-036 : connexion, déconnexion, compte courant ------------------------------------------------------

@app.post("/auth/connexion")
def se_connecter(i: Identifiants, request: Request, response: Response,
                 c: psycopg.Connection = Depends(connexion)) -> dict:
    """Ouvre une session (cookie HttpOnly). Même message d'erreur quel que soit le motif ; 429 si bloqué."""
    verifier_origine(request)
    adresse = request.client.host if request.client else "inconnue"
    try:
        ouverte = connecter_compte(c, i.nom, i.mot_de_passe, adresse, maintenant())
    except TropDeTentatives:
        raise HTTPException(status_code=429, detail="Trop de tentatives : réessayez dans 15 minutes.")
    except ConnexionRefusee:
        raise HTTPException(status_code=401, detail="Nom d'utilisateur ou mot de passe incorrect.")
    response.set_cookie(NOM_COOKIE, ouverte.jeton, httponly=True, samesite="strict", secure=COOKIE_SECURISE,
                        max_age=int(DUREE_MAX.total_seconds()), path="/")
    return {"compte": ouverte.compte}


@app.post("/auth/deconnexion")
def se_deconnecter(response: Response, u: Utilisateur = Depends(TOUS), c: psycopg.Connection = Depends(connexion)) -> dict:
    """Ferme la session courante et efface le cookie."""
    depot.revoquer_session(c, u.jeton)
    response.delete_cookie(NOM_COOKIE, path="/")
    return {"deconnecte": True}


@app.get("/auth/moi")
def moi(u: Utilisateur = Depends(TOUS)) -> dict:
    """Compte de la session (nom et rôle), pour adapter l'interface."""
    return {"compte": {"id": u.id, "nom": u.nom, "role": u.role}}


@app.post("/auth/mot-de-passe")
def changer_mot_de_passe(m: ChangementMotDePasse, response: Response, u: Utilisateur = Depends(TOUS),
                         c: psycopg.Connection = Depends(connexion)) -> dict:
    """Change son propre mot de passe ; toutes ses sessions sont fermées (reconnexion demandée)."""
    trouve = depot.compte_par_nom(c, u.nom)
    if not mots_de_passe.verifier(trouve["mot_de_passe"] if trouve else None, m.actuel):
        raise HTTPException(status_code=400, detail="Mot de passe actuel incorrect.")
    try:
        depot.modifier_compte(c, u.id, mot_de_passe=m.nouveau)
    except ValueError as erreur:
        raise HTTPException(status_code=422, detail=str(erreur))
    response.delete_cookie(NOM_COOKIE, path="/")
    return {"change": True, "message": "Mot de passe changé : reconnectez-vous."}


# --- Contrats (analyste : les siens ; relecteur : ceux de l'équipe) ------------------------------------

@app.get("/contrats")
def contrats(s: Services = Depends(services), c: psycopg.Connection = Depends(connexion),
             u: Utilisateur = Depends(LECTEUR)) -> dict:
    """Contrats importés visibles par le compte."""
    return {"contrats": s.lister_contrats(c, u.id, equipe=u.role == RELECTEUR), "avertissement": AVERTISSEMENT}


@app.post("/contrats")
async def importer(fichier: UploadFile = File(...), s: Services = Depends(services),
                   c: psycopg.Connection = Depends(connexion), u: Utilisateur = Depends(LECTEUR)) -> dict:
    """Importe un contrat PDF : extraction, segments avec pages, vecteurs, clauses (F1, F2, F5)."""
    if not (fichier.filename or "").lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Seuls les fichiers PDF sont acceptés.")
    resume = s.importer_pdf(c, await fichier.read(), fichier.filename, u.id)
    return {**resume, "avertissement": AVERTISSEMENT}


@app.get("/contrats/{contrat_id}/clauses")
def clauses(contrat_id: int, s: Services = Depends(services), c: psycopg.Connection = Depends(connexion),
            u: Utilisateur = Depends(LECTEUR)) -> dict:
    """Clauses détectées (F2), chacune avec sa citation exacte, sa page et ses positions."""
    contrat = _contrat_ou_404(s, c, contrat_id, u)
    return {"contrat": contrat, "clauses": s.clauses(c, contrat_id), "avertissement": AVERTISSEMENT}


@app.post("/contrats/{contrat_id}/questions")
def questions(contrat_id: int, q: Question, s: Services = Depends(services),
              c: psycopg.Connection = Depends(connexion), u: Utilisateur = Depends(LECTEUR)) -> dict:
    """Réponse citant exactement le contrat, ou abstention (F5)."""
    _contrat_ou_404(s, c, contrat_id, u)
    return {**s.repondre(c, contrat_id, q.question, q.mode, u.id), "avertissement": AVERTISSEMENT}


@app.post("/explications")
def explications(q: Question, s: Services = Depends(services), c: psycopg.Connection = Depends(connexion),
                 u: Utilisateur = Depends(LECTEUR)) -> dict:
    """Mode « Expliquer un terme » (D-027) : corpus explicatif seul, avec attribution ; information générale."""
    return {**s.expliquer(c, q.question, u.id), "avertissement": AVERTISSEMENT}


@app.get("/contrats/{contrat_id}/alertes")
def alertes(contrat_id: int, s: Services = Depends(services), c: psycopg.Connection = Depends(connexion),
            u: Utilisateur = Depends(LECTEUR)) -> dict:
    """Points à vérifier entre clauses (F3) — **expérimental** (D-018)."""
    _contrat_ou_404(s, c, contrat_id, u)
    return {"experimental": True, "alertes": s.alertes(c, contrat_id, u.id),
            "note": "Fonctionnalité expérimentale : la règle v1 signale beaucoup de paires ; "
                    "chaque alerte est un point à relire, jamais une contradiction établie.",
            "avertissement": AVERTISSEMENT}


@app.post("/contrats/{contrat_id}/nli")
def nli(contrat_id: int, h: Hypothese, s: Services = Depends(services), c: psycopg.Connection = Depends(connexion),
        u: Utilisateur = Depends(LECTEUR)) -> dict:
    """Le contrat implique-t-il, contredit-il ou ignore-t-il l'hypothèse ? (F4, conçu pour les NDA)."""
    _contrat_ou_404(s, c, contrat_id, u)
    return {**s.nli_hypothese(c, contrat_id, h.hypothese, u.id),
            "note": "Modèle entraîné sur des accords de confidentialité (ContractNLI).",
            "avertissement": AVERTISSEMENT}


# --- Séance 4 : PDF surligné, revues, traçabilité, rapports (aucun modèle modifié, D-031) -------------

@app.get("/contrats/{contrat_id}/pages/{numero}/image")
def image_page(contrat_id: int, numero: int, familles: str = Query(default=""), segment: int | None = None,
               s: Services = Depends(services), c: psycopg.Connection = Depends(connexion),
               u: Utilisateur = Depends(LECTEUR)) -> Response:
    """Page du PDF en image, clauses des familles demandées surlignées (couleur par famille) (F6)."""
    _contrat_ou_404(s, c, contrat_id, u)
    image = s.image_page(c, contrat_id, numero, [f for f in familles.split(",") if f], segment)
    if image is None:
        raise HTTPException(status_code=404, detail="PDF d'origine indisponible ou page inexistante.")
    return Response(content=image, media_type="image/png")


@app.post("/contrats/{contrat_id}/revues")
def definir_revue(contrat_id: int, r: Revue, s: Services = Depends(services),
                  c: psycopg.Connection = Depends(connexion), u: Utilisateur = Depends(LECTEUR)) -> dict:
    """Change le statut de revue d'une clause, d'une alerte ou d'une réponse ; chaque changement est tracé.

    Analyste : « à vérifier » sur ses contrats ; relecteur : les trois statuts, sur les contrats de l'équipe.
    """
    _contrat_ou_404(s, c, contrat_id, u)
    if not droits.peut_changer_statut(u.role, r.statut):
        raise HTTPException(status_code=403, detail="Seul un relecteur peut marquer « vérifié » ou « rejeté ».")
    if not s.cle_du_contrat(c, contrat_id, r.cible, r.cle):
        raise HTTPException(status_code=404, detail="Élément introuvable dans ce contrat.")
    return s.definir_revue(c, contrat_id, r.cible, r.cle, r.statut, r.note, u.id)


@app.get("/contrats/{contrat_id}/revues")
def revues(contrat_id: int, s: Services = Depends(services), c: psycopg.Connection = Depends(connexion),
           u: Utilisateur = Depends(LECTEUR)) -> dict:
    """Statuts de revue du contrat."""
    _contrat_ou_404(s, c, contrat_id, u)
    return {"revues": s.revues(c, contrat_id)}


@app.get("/contrats/{contrat_id}/revues/historique")
def historique_revues(contrat_id: int, s: Services = Depends(services), c: psycopg.Connection = Depends(connexion),
                      u: Utilisateur = Depends(LECTEUR)) -> dict:
    """Historique des changements de statut (qui, quand, ancien et nouveau statut) — D-036."""
    _contrat_ou_404(s, c, contrat_id, u)
    return {"historique": s.historique_revues(c, contrat_id)}


@app.get("/contrats/{contrat_id}/executions")
def executions(contrat_id: int, s: Services = Depends(services), c: psycopg.Connection = Depends(connexion),
               u: Utilisateur = Depends(LECTEUR)) -> dict:
    """Historique des questions, hypothèses et alertes du contrat (F7)."""
    _contrat_ou_404(s, c, contrat_id, u)
    return {"executions": s.executions(c, contrat_id)}


@app.get("/executions/{execution_id}")
def execution(execution_id: int, s: Services = Depends(services), c: psycopg.Connection = Depends(connexion),
              u: Utilisateur = Depends(LECTEUR)) -> dict:
    """Trace complète d'une réponse ou d'une alerte : versions des modèles, paramètres, passages récupérés (F7)."""
    trace = s.execution(c, execution_id)
    if trace is not None and trace["contrat_id"] is not None:
        _contrat_ou_404(s, c, trace["contrat_id"], u)
    elif trace is not None and trace.get("utilisateur_id") != u.id:
        trace = None  # explication d'un autre compte : traitée comme inexistante
    if trace is None:
        raise HTTPException(status_code=404, detail="Exécution introuvable.")
    return trace


@app.get("/contrats/{contrat_id}/rapport.json")
def rapport_json(contrat_id: int, s: Services = Depends(services), c: psycopg.Connection = Depends(connexion),
                 u: Utilisateur = Depends(LECTEUR)) -> Response:
    """Rapport complet au format JSON (téléchargement) ; l'export est tracé (sans contenu)."""
    _contrat_ou_404(s, c, contrat_id, u)
    import json
    contenu = json.dumps(s.rapport(c, contrat_id, u.id), ensure_ascii=False, indent=2, default=str)
    s.tracer_export(c, contrat_id, "json", u.id)
    return Response(content=contenu, media_type="application/json",
                    headers={"Content-Disposition": f'attachment; filename="rapport_contrat_{contrat_id}.json"'})


@app.get("/contrats/{contrat_id}/rapport.pdf")
def rapport_pdf(contrat_id: int, s: Services = Depends(services), c: psycopg.Connection = Depends(connexion),
                u: Utilisateur = Depends(LECTEUR)) -> Response:
    """Rapport complet au format PDF (téléchargement) ; l'export est tracé (sans contenu)."""
    _contrat_ou_404(s, c, contrat_id, u)
    contenu = s.rapport_pdf(c, contrat_id, u.id)
    s.tracer_export(c, contrat_id, "pdf", u.id)
    return Response(content=contenu, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="rapport_contrat_{contrat_id}.pdf"'})


@app.get("/comparaisons")
def comparaison(v1: int, v2: int, s: Services = Depends(services), c: psycopg.Connection = Depends(connexion),
                u: Utilisateur = Depends(LECTEUR)) -> dict:
    """Comparaison de deux versions d'un contrat : passages ajoutés, supprimés, modifiés (CDC 360, D-021)."""
    _contrat_ou_404(s, c, v1, u)
    _contrat_ou_404(s, c, v2, u)
    return {**s.comparer_versions(c, v1, v2, u.id), "avertissement": AVERTISSEMENT}


@app.get("/contrats/{contrat_id}/pages")
def pages(contrat_id: int, s: Services = Depends(services), c: psycopg.Connection = Depends(connexion),
          u: Utilisateur = Depends(LECTEUR)) -> dict:
    """Pages du contrat : dimensions et statut d'extraction (affichage du PDF et du surlignage)."""
    contrat = _contrat_ou_404(s, c, contrat_id, u)
    return {"contrat": contrat, "pages": s.pages(c, contrat_id)}


@app.get("/contrats/{contrat_id}/segments/{segment_id}")
def segment(contrat_id: int, segment_id: int, s: Services = Depends(services), c: psycopg.Connection = Depends(connexion),
            u: Utilisateur = Depends(LECTEUR)) -> dict:
    """Provenance d'un segment (affichage : encadrer un passage cité dans la page)."""
    _contrat_ou_404(s, c, contrat_id, u)
    resultat = s.segment(c, contrat_id, segment_id)
    if resultat is None:
        raise HTTPException(status_code=404, detail="Segment introuvable dans ce contrat.")
    return resultat
