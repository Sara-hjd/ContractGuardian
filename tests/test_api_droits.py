"""Tests des droits de l'API par rôle (D-036), avec une vraie base PostgreSQL temporaire.

Deux analystes (ana, bob), un relecteur (rel) et un administrateur (adm) ; un contrat pour chaque analyste.
Les tests passent par la vraie connexion (cookie de session), sans modèle (aucun calcul de F2 à F5).
"""

from collections.abc import Iterator

import pytest

pytest.importorskip("fastapi")
from fastapi.routing import APIRoute  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from cg.api import app as module  # noqa: E402
from cg.api import securite  # noqa: E402
from cg.api.services import Services  # noqa: E402

MDP = "mot-de-passe-de-test"
PUBLIQUES = {("GET", "/sante"), ("POST", "/auth/connexion")}


@pytest.fixture
def monde(base, base_test) -> Iterator[dict]:
    """Comptes, deux contrats (un par analyste) avec une clause chacun, et l'API branchée sur la base temporaire."""
    from cg.comptes import depot
    from cg.stockage.connexion import connecter

    ids = {nom: depot.creer_utilisateur(base, nom, role, MDP)
           for nom, role in (("ana", "analyste"), ("bob", "analyste"), ("rel", "relecteur"), ("adm", "administrateur"))}
    contrats, clauses, segments = {}, {}, {}
    with base.cursor() as c:
        for nom in ("ana", "bob"):
            texte = f"The term of this Agreement is two years ({nom})."
            c.execute("""INSERT INTO contrats (titre, source, mode_extraction, texte_complet, nb_pages, proprietaire_id)
                         VALUES (%s, 'import', 'essai', %s, 1, %s) RETURNING id""", (f"contrat-{nom}", texte, ids[nom]))
            cid = c.fetchone()[0]
            c.execute("INSERT INTO pages (contrat_id, numero, debut, fin) VALUES (%s, 1, 0, %s)", (cid, len(texte)))
            c.execute("INSERT INTO segments (contrat_id, page, debut, fin, texte) VALUES (%s, 1, 0, %s, %s) RETURNING id",
                      (cid, len(texte), texte))
            sid = c.fetchone()[0]
            c.execute("INSERT INTO segments (contrat_id, page, debut, fin, texte) VALUES (%s, 1, 1, 2, 'h') RETURNING id", (cid,))
            segments[nom] = (sid, c.fetchone()[0])
            c.execute("""INSERT INTO resultats (segment_id, tache, etiquette, score, modele)
                         VALUES (%s, 'extraction', 'durée', 0.9, 'essai') RETURNING id""", (sid,))
            contrats[nom], clauses[nom] = cid, c.fetchone()[0]

    def connexion_test():
        with connecter(base_test) as c:
            yield c

    module.app.dependency_overrides[module.connexion] = connexion_test
    module.app.dependency_overrides[module.services] = lambda: Services()
    yield {"ids": ids, "contrats": contrats, "clauses": clauses, "segments": segments, "base": base}
    module.app.dependency_overrides.clear()


def client_de(nom: str | None) -> TestClient:
    """Client HTTP connecté avec le compte ``nom`` (cookie de session), ou anonyme si ``None``."""
    client = TestClient(module.app)
    if nom:
        r = client.post("/auth/connexion", json={"nom": nom, "mot_de_passe": MDP})
        assert r.status_code == 200, r.text
    return client


def _a_une_exigence(dependant) -> bool:
    return any(isinstance(d.call, securite.Exige) or _a_une_exigence(d) for d in dependant.dependencies)


# --- Chaque route exige un rôle ------------------------------------------------------------------------------

def test_chaque_route_exige_un_role() -> None:
    """Toutes les routes déclarent ``exiger(...)``, sauf /sante et /auth/connexion."""
    sans = [(m, r.path) for r in module.app.routes if isinstance(r, APIRoute) for m in r.methods
            if (m, r.path) not in PUBLIQUES and not _a_une_exigence(r.dependant)]
    assert sans == []


def test_chaque_route_refuse_sans_session(monde) -> None:
    """Sans cookie, toutes les routes protégées répondent 401 (paramètres de chemin remplacés par 1)."""
    import re

    anonyme = client_de(None)
    for route in module.app.routes:
        if not isinstance(route, APIRoute):
            continue
        for methode in route.methods:
            if (methode, route.path) in PUBLIQUES:
                continue
            chemin = re.sub(r"\{[^}]+\}", "1", route.path)
            assert anonyme.request(methode, chemin).status_code == 401, (methode, route.path)


# --- Analyste ------------------------------------------------------------------------------------------------

def test_analyste_ne_voit_que_ses_contrats(monde) -> None:
    ana = client_de("ana")
    assert [c["titre"] for c in ana.get("/contrats").json()["contrats"]] == ["contrat-ana"]
    bob_id = monde["contrats"]["bob"]
    for chemin in (f"/contrats/{bob_id}/clauses", f"/contrats/{bob_id}/pages", f"/contrats/{bob_id}/revues",
                   f"/contrats/{bob_id}/executions", f"/contrats/{bob_id}/revues/historique",
                   f"/contrats/{bob_id}/rapport.json", f"/contrats/{bob_id}/segments/{monde['segments']['bob'][0]}",
                   f"/comparaisons?v1={monde['contrats']['ana']}&v2={bob_id}"):
        r = ana.get(chemin)
        assert r.status_code == 404 and r.json()["detail"] == "Contrat introuvable.", chemin
    assert ana.get(f"/contrats/{monde['contrats']['ana']}/clauses").status_code == 200


def test_relecteur_voit_les_contrats_de_l_equipe(monde) -> None:
    rel = client_de("rel")
    assert {c["titre"] for c in rel.get("/contrats").json()["contrats"]} == {"contrat-ana", "contrat-bob"}
    assert rel.get(f"/contrats/{monde['contrats']['bob']}/clauses").status_code == 200


def test_administrateur_n_accede_pas_au_contenu(monde) -> None:
    adm = client_de("adm")
    assert adm.get("/contrats").status_code == 403
    assert adm.get(f"/contrats/{monde['contrats']['ana']}/clauses").status_code == 403


def test_trace_d_un_autre_contrat_introuvable(monde) -> None:
    services = Services()
    trace = services.tracer_export(monde["base"], monde["contrats"]["bob"], "json", monde["ids"]["bob"])
    assert client_de("ana").get(f"/executions/{trace}").status_code == 404
    assert client_de("bob").get(f"/executions/{trace}").status_code == 200


# --- Revues : analyste « à vérifier », relecteur « vérifié » / « rejeté », tout est tracé ---------------------

def _revue(client: TestClient, contrat_id: int, cle, statut: str, cible: str = "clause"):
    return client.post(f"/contrats/{contrat_id}/revues", json={"cible": cible, "cle": str(cle), "statut": statut})


def test_revues_selon_le_role_et_tracees(monde) -> None:
    ana, rel = client_de("ana"), client_de("rel")
    cid, cle = monde["contrats"]["ana"], monde["clauses"]["ana"]
    r = _revue(ana, cid, cle, "a_verifier")
    assert r.status_code == 200 and r.json()["ancien_statut"] is None
    assert _revue(ana, cid, cle, "verifie").status_code == 403
    assert _revue(ana, cid, cle, "rejete").status_code == 403
    r = _revue(rel, cid, cle, "verifie")
    assert r.status_code == 200 and r.json()["ancien_statut"] == "a_verifier"
    historique = rel.get(f"/contrats/{cid}/revues/historique").json()["historique"]
    assert [(h["par"], h["ancien_statut"], h["nouveau_statut"]) for h in historique] == [
        ("rel", "a_verifier", "verifie"), ("ana", None, "a_verifier")]
    assert all(h["quand"] for h in historique)
    assert ana.get(f"/contrats/{cid}/revues").json()["revues"][f"clause:{cle}"] == {
        **ana.get(f"/contrats/{cid}/revues").json()["revues"][f"clause:{cle}"], "statut": "verifie", "par": "rel"}


def test_revue_d_une_alerte(monde) -> None:
    a, b = monde["segments"]["ana"]
    cid = monde["contrats"]["ana"]
    assert _revue(client_de("ana"), cid, f"{a}-{b}", "a_verifier", "alerte").status_code == 200
    assert _revue(client_de("rel"), cid, f"{a}-{b}", "rejete", "alerte").status_code == 200


def test_revue_refusee_hors_du_contrat(monde) -> None:
    ana, bob = client_de("ana"), client_de("bob")
    # Clé d'un autre contrat passée avec son propre contrat : refusée.
    assert _revue(ana, monde["contrats"]["ana"], monde["clauses"]["bob"], "a_verifier").status_code == 404
    # Contrat d'un autre : introuvable.
    assert _revue(bob, monde["contrats"]["ana"], monde["clauses"]["ana"], "a_verifier").status_code == 404
    assert _revue(client_de("adm"), monde["contrats"]["ana"], monde["clauses"]["ana"], "a_verifier").status_code == 403


# --- Sessions et connexion --------------------------------------------------------------------------------

@pytest.mark.parametrize("expiration", ["inactivite", "duree_max", "revoquee"])
def test_session_expiree_refusee(monde, expiration: str) -> None:
    ana = client_de("ana")
    assert ana.get("/auth/moi").status_code == 200
    sql = {"inactivite": "UPDATE sessions SET derniere_activite = now() - interval '31 minutes'",
           "duree_max": "UPDATE sessions SET expire_le = now() - interval '1 second'",
           "revoquee": "UPDATE sessions SET revoquee_le = now()"}[expiration]
    monde["base"].execute(sql)
    assert ana.get("/auth/moi").status_code == 401
    assert ana.get("/contrats").status_code == 401


def test_deconnexion(monde) -> None:
    ana = client_de("ana")
    assert ana.post("/auth/deconnexion").status_code == 200
    assert ana.get("/auth/moi").status_code == 401


def test_compte_desactive_refuse_meme_avec_session(monde) -> None:
    ana = client_de("ana")
    monde["base"].execute("UPDATE utilisateurs SET actif = false WHERE nom = 'ana'")
    assert ana.get("/auth/moi").status_code == 401


def test_connexion_bloquee_apres_cinq_echecs(monde) -> None:
    anonyme = client_de(None)
    for _ in range(5):
        r = anonyme.post("/auth/connexion", json={"nom": "ana", "mot_de_passe": "faux-mot-de-passe"})
        assert r.status_code == 401 and r.json()["detail"] == "Nom d'utilisateur ou mot de passe incorrect."
    assert anonyme.post("/auth/connexion", json={"nom": "ana", "mot_de_passe": MDP}).status_code == 429


def test_nom_inconnu_meme_message(monde) -> None:
    r = client_de(None).post("/auth/connexion", json={"nom": "personne", "mot_de_passe": MDP})
    assert r.status_code == 401 and r.json()["detail"] == "Nom d'utilisateur ou mot de passe incorrect."


def test_cookie_httponly_et_strict(monde) -> None:
    r = TestClient(module.app).post("/auth/connexion", json={"nom": "ana", "mot_de_passe": MDP})
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie and "cg_session=" in cookie


def test_origine_etrangere_refusee(monde) -> None:
    r = TestClient(module.app).post("/auth/connexion", json={"nom": "ana", "mot_de_passe": MDP},
                                    headers={"Origin": "http://site-malveillant.example"})
    assert r.status_code == 403
    ana = client_de("ana")
    r = ana.post(f"/contrats/{monde['contrats']['ana']}/revues", headers={"Origin": "http://site-malveillant.example"},
                 json={"cible": "clause", "cle": str(monde["clauses"]["ana"]), "statut": "a_verifier"})
    assert r.status_code == 403


def test_changer_son_mot_de_passe(monde) -> None:
    ana = client_de("ana")
    assert ana.post("/auth/mot-de-passe", json={"actuel": "faux", "nouveau": "nouveau-mot-de-passe"}).status_code == 400
    assert ana.post("/auth/mot-de-passe", json={"actuel": MDP, "nouveau": "court"}).status_code == 422
    assert ana.post("/auth/mot-de-passe", json={"actuel": MDP, "nouveau": "nouveau-mot-de-passe"}).status_code == 200
    assert ana.get("/auth/moi").status_code == 401  # sessions fermées
    assert TestClient(module.app).post("/auth/connexion", json={"nom": "ana", "mot_de_passe": "nouveau-mot-de-passe"}).status_code == 200


# --- Tableau de bord administrateur (étape 3) ---------------------------------------------------------------

ROUTES_ADMIN_LECTURE = ("/admin/qualite", "/admin/fonctionnalites", "/admin/gel", "/admin/utilisation", "/admin/traces", "/admin/sante",
                        "/admin/utilisateurs")


@pytest.mark.parametrize("nom", ["ana", "rel"])
def test_routes_admin_interdites_aux_autres_roles(monde, nom: str) -> None:
    client = client_de(nom)
    for chemin in ROUTES_ADMIN_LECTURE:
        assert client.get(chemin).status_code == 403, chemin
    assert client.post("/admin/utilisateurs", json={"nom": "intrus", "role": "administrateur"}).status_code == 403
    assert client.patch(f"/admin/utilisateurs/{monde['ids']['ana']}", json={"role": "administrateur"}).status_code == 403
    assert client.post(f"/admin/utilisateurs/{monde['ids']['ana']}/mot-de-passe").status_code == 403


def test_tableau_de_bord_lisible_par_l_administrateur(monde) -> None:
    adm = client_de("adm")
    for chemin in ROUTES_ADMIN_LECTURE:
        assert adm.get(chemin).status_code == 200, chemin
    gel = adm.get("/admin/gel").json()
    assert gel["version"].startswith("D-031") and {m["nom"] for m in gel["modeles"]} >= {"f2-cuad", "f4-nli"}
    assert "non scientifiques" in adm.get("/admin/utilisation").json()["mention"]
    qualite = adm.get("/admin/qualite").json()
    assert "une seule fois" in qualite["mention"] and "2026-11-30" in qualite["mention"]
    sante = adm.get("/admin/sante").json()["composants"]
    assert sante["base"]["statut"] == "ok" and sante["api"]["statut"] == "ok"


def test_fonctionnalites_selon_le_referentiel(monde) -> None:
    """D-037 : 7 fiches, statuts connus, mentions « après coup » et F3 sans qualité mesurée, aucun fichier modifié."""
    import hashlib

    from cg.api import fiches_fonctionnalites as module_fiches
    fichiers = sorted(module_fiches.RESULTATS.glob("evaluation_finale_*")) + [module_fiches.tableau_de_bord.MLFLOW]
    empreinte = lambda: {f.name: hashlib.md5(f.read_bytes()).hexdigest() for f in fichiers if f.exists()}  # noqa: E731
    avant = empreinte()
    donnees = client_de("adm").get("/admin/fonctionnalites").json()
    assert empreinte() == avant  # lecture seule : aucun fichier de résultats touché
    if not donnees["disponible"]:
        pytest.skip("résultats de l'évaluation finale absents (fichiers locaux)")
    fiches = {f["cle"]: f for f in donnees["fiches"]}
    assert list(fiches) == ["F1", "F2", "F3", "F4", "F5", "F6", "F7"]
    for f in fiches.values():
        assert f["metriques"] and f["referentiel"] and f["role"] and f["analogie"]
        assert {x["statut"] for x in f["metriques"] + f["analyses"]} <= set(donnees["statuts"])
        assert sum(x["principale"] for x in f["metriques"]) >= 1
        assert "jamais sur le test" in f["essais"]["mention"]
    assert donnees["regle"].startswith("Tout calcul fait après le test")
    assert "Calculé après coup le 2026-12-20" in donnees["mention_apres_coup"]
    f3 = fiches["F3"]
    assert "Aucune qualité n'est mesurée" in f3["avertissement"]
    assert f3["resultats"]["toujours_alerter"] == f3["resultats"]["paires"] == 47 and f3["resultats"]["alertes"] == 41
    latence = fiches["F5"]["resultats"]["latence"]["test"]
    assert latence["p50_s"] <= latence["p95_s"] and latence["mention"] == donnees["mention_apres_coup"]
    assert sum(latence["issues"].values()) == latence["questions"]
    assert all(v is not None for v in fiches["F5"]["resultats"]["fidelite"].values())
    confusion = next(a for a in fiches["F2"]["analyses"] if a["attendu"] == "Matrice de confusion")
    assert confusion["statut"] == "non_mesuree" and "Rien n'est relancé" in confusion["commentaire"]
    assert fiches["F7"]["resultats"]["direct"]["non_tracables"] == 0
    # Graphiques de l'ancienne section « Qualité » redistribués : indicateurs, calibration et courbes.
    assert {i["fonction"] for k in ("F2", "F4", "F5") for i in fiches[k]["resultats"]["indicateurs"]} == {"F2", "F4", "F5"}
    assert fiches["F2"]["resultats"]["calibration"] and fiches["F4"]["resultats"]["calibration"]
    assert fiches["F2"]["resultats"]["methodes"]


def test_traces_admin_sans_contenu(monde) -> None:
    services = Services()
    secret = "What is the secret liability cap of Ana?"
    services._tracer(monde["base"], monde["contrats"]["ana"], "question_rag", {"question": secret},
                     [{"segment_id": 1, "extrait": "The cap is ten dollars."}],
                     {"abstention": False, "citations": [{"extrait": "The cap is ten dollars."}]}, 0.0, monde["ids"]["ana"])
    reponse = client_de("adm").get("/admin/traces")
    assert secret not in reponse.text and "ten dollars" not in reponse.text and "contrat-ana" not in reponse.text
    trace = reponse.json()["executions"][0]
    assert trace["par"] == "ana" and trace["type"] == "question_rag" and trace["abstention"] is False


def test_gestion_des_comptes(monde) -> None:
    adm = client_de("adm")
    r = adm.post("/admin/utilisateurs", json={"nom": "nouvelle", "role": "analyste"})
    assert r.status_code == 200 and len(r.json()["mot_de_passe_provisoire"]) >= 16
    provisoire = r.json()["mot_de_passe_provisoire"]
    assert adm.post("/admin/utilisateurs", json={"nom": "nouvelle", "role": "analyste"}).status_code == 409
    nouvelle = TestClient(module.app)
    assert nouvelle.post("/auth/connexion", json={"nom": "nouvelle", "mot_de_passe": provisoire}).status_code == 200
    uid = r.json()["compte"]["id"]
    # Passage en relecteur : sa session est fermée, le nouveau rôle s'applique à la reconnexion.
    assert adm.patch(f"/admin/utilisateurs/{uid}", json={"role": "relecteur"}).json()["compte"]["role"] == "relecteur"
    assert nouvelle.get("/auth/moi").status_code == 401
    # Désactivation : connexion refusée.
    assert adm.patch(f"/admin/utilisateurs/{uid}", json={"actif": False}).status_code == 200
    assert TestClient(module.app).post("/auth/connexion", json={"nom": "nouvelle", "mot_de_passe": provisoire}).status_code == 401
    # Garde-fous.
    assert adm.patch(f"/admin/utilisateurs/{monde['ids']['adm']}", json={"actif": False}).status_code == 409
    assert adm.patch("/admin/utilisateurs/999999", json={"actif": False}).status_code == 404
    comptes = adm.get("/admin/utilisateurs").json()["utilisateurs"]
    assert all("mot_de_passe" not in c for c in comptes) and {c["nom"] for c in comptes} >= {"ana", "nouvelle"}


def test_reinitialiser_un_mot_de_passe(monde) -> None:
    adm, ana = client_de("adm"), client_de("ana")
    provisoire = adm.post(f"/admin/utilisateurs/{monde['ids']['ana']}/mot-de-passe").json()["mot_de_passe_provisoire"]
    assert ana.get("/auth/moi").status_code == 401
    assert TestClient(module.app).post("/auth/connexion", json={"nom": "ana", "mot_de_passe": provisoire}).status_code == 200
