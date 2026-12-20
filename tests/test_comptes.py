"""Tests des comptes, mots de passe, sessions et droits (D-036).

Les premiers tests n'ont besoin ni de base ni de réseau ; ceux qui prennent la fixture ``base`` utilisent une
base PostgreSQL temporaire (voir ``conftest.py``) et sont ignorés si la base ne répond pas.
"""

import stat
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from cg.comptes import droits, mots_de_passe
from cg.comptes.sessions import DUREE_MAX, EtatSession, empreinte_jeton, est_valide, nouveau_jeton

T0 = datetime(2026, 12, 15, 9, 0, tzinfo=timezone.utc)
MDP = "correct-horse-battery"


# --- Sans base --------------------------------------------------------------------------------------------

def test_empreinte_argon2id_et_verification() -> None:
    empreinte = mots_de_passe.hacher(MDP)
    assert empreinte.startswith("$argon2id$") and MDP not in empreinte
    assert mots_de_passe.hacher(MDP) != empreinte  # sel aléatoire : deux empreintes différentes
    assert mots_de_passe.verifier(empreinte, MDP)
    assert not mots_de_passe.verifier(empreinte, MDP + "x")
    assert not mots_de_passe.verifier(None, MDP)            # compte inexistant
    assert not mots_de_passe.verifier("pas-une-empreinte", MDP)


def test_mot_de_passe_trop_court_refuse() -> None:
    with pytest.raises(ValueError):
        mots_de_passe.hacher("court")


def test_jeton_et_empreinte() -> None:
    jeton, empreinte = nouveau_jeton()
    assert len(jeton) >= 43 and empreinte == empreinte_jeton(jeton) and jeton not in empreinte
    assert nouveau_jeton()[0] != jeton


@pytest.mark.parametrize(("activite", "revoquee", "attendu"), [
    (timedelta(minutes=0), None, True),
    (timedelta(minutes=29), None, True),
    (timedelta(minutes=31), None, False),                # 30 min d'inactivité dépassées
    (timedelta(minutes=0), T0, False),                   # déconnectée
])
def test_validite_session(activite: timedelta, revoquee: datetime | None, attendu: bool) -> None:
    etat = EtatSession(T0, T0 + DUREE_MAX, T0, revoquee)
    assert est_valide(etat, T0 + activite) is attendu


def test_session_expiree_apres_huit_heures_meme_active() -> None:
    maintenant = T0 + DUREE_MAX + timedelta(seconds=1)
    assert not est_valide(EtatSession(T0, T0 + DUREE_MAX, maintenant - timedelta(minutes=1), None), maintenant)


def test_droits_de_lecture_des_contrats() -> None:
    assert droits.peut_lire_contrat("analyste", 1, 1)
    assert not droits.peut_lire_contrat("analyste", 1, 2)       # contrat d'un autre
    assert not droits.peut_lire_contrat("analyste", 1, None)    # contrat CUAD, sans propriétaire
    assert droits.peut_lire_contrat("relecteur", 1, 2)          # contrats de l'équipe
    assert not droits.peut_lire_contrat("relecteur", 1, None)
    assert not droits.peut_lire_contrat("administrateur", 1, 1)  # jamais le contenu des contrats


def test_droits_de_revue() -> None:
    assert droits.peut_changer_statut("analyste", "a_verifier")
    assert not droits.peut_changer_statut("analyste", "verifie")
    assert not droits.peut_changer_statut("analyste", "rejete")
    assert all(droits.peut_changer_statut("relecteur", s) for s in droits.STATUTS)
    assert not any(droits.peut_changer_statut("administrateur", s) for s in droits.STATUTS)
    assert not droits.peut_changer_statut("relecteur", "invente")


def test_secrets_remplis_sans_ecraser(tmp_path: Path) -> None:
    from cg.comptes.creer_comptes import CLES_MOTS_DE_PASSE, remplir_secrets

    env = tmp_path / ".env"
    env.write_text("POSTGRES_USER=cg\nCG_ADMIN_MOT_DE_PASSE=deja-choisi-par-sara\nCG_DEMO_ADMIN_MOT_DE_PASSE=\n", encoding="utf-8")
    remplies = remplir_secrets(env)
    assert "CG_ADMIN_MOT_DE_PASSE" not in remplies and len(remplies) == len(CLES_MOTS_DE_PASSE) - 1
    texte = env.read_text(encoding="utf-8")
    assert "CG_ADMIN_MOT_DE_PASSE=deja-choisi-par-sara" in texte and "POSTGRES_USER=cg" in texte
    valeurs = dict(ligne.split("=", 1) for ligne in texte.splitlines())
    assert all(len(valeurs[c]) >= 24 for c in remplies)
    assert stat.S_IMODE(env.stat().st_mode) == 0o600
    assert remplir_secrets(env) == [] and env.read_text(encoding="utf-8") == texte


# --- Avec la base temporaire ------------------------------------------------------------------------------

def test_connexion_reussie_puis_session_lisible(base) -> None:
    from cg.comptes import depot
    from cg.comptes.authentification import connecter_compte

    uid = depot.creer_utilisateur(base, "ana", "analyste", MDP)
    ouverte = connecter_compte(base, "Ana ", MDP, "10.0.0.1", T0)  # nom normalisé (espaces, majuscules)
    etat, compte = depot.lire_session(base, ouverte.jeton)
    assert compte == {"id": uid, "nom": "ana", "role": "analyste", "actif": True}
    assert est_valide(etat, T0 + timedelta(minutes=1))
    with base.cursor() as c:
        c.execute("SELECT count(*) FROM sessions WHERE jeton_empreinte = %s", (ouverte.jeton,))
        assert c.fetchone()[0] == 0  # le jeton lui-même n'est jamais stocké


@pytest.mark.parametrize("cas", ["mauvais mot de passe", "nom inconnu", "compte désactivé"])
def test_connexion_refusee_sans_detail(base, cas: str) -> None:
    from cg.comptes import depot
    from cg.comptes.authentification import ConnexionRefusee, connecter_compte

    uid = depot.creer_utilisateur(base, "ana", "analyste", MDP)
    nom, mdp = ("ana", "mauvais-mot-de-passe") if cas == "mauvais mot de passe" else (
        ("personne", MDP) if cas == "nom inconnu" else ("ana", MDP))
    if cas == "compte désactivé":
        depot.modifier_compte(base, uid, actif=False)
    with pytest.raises(ConnexionRefusee):
        connecter_compte(base, nom, mdp, "10.0.0.1", T0)


def test_blocage_apres_cinq_echecs(base) -> None:
    from cg.comptes import depot
    from cg.comptes.authentification import ConnexionRefusee, TropDeTentatives, connecter_compte

    depot.creer_utilisateur(base, "ana", "analyste", MDP)
    for k in range(5):
        with pytest.raises(ConnexionRefusee):
            connecter_compte(base, "ana", "mauvais-mot-de-passe", "10.0.0.1", T0 + timedelta(seconds=k))
    with pytest.raises(TropDeTentatives):  # même le bon mot de passe est refusé pendant le blocage
        connecter_compte(base, "ana", MDP, "10.0.0.1", T0 + timedelta(minutes=1))
    assert connecter_compte(base, "ana", MDP, "10.0.0.1", T0 + timedelta(minutes=16)).jeton  # blocage levé


def test_une_reussite_remet_le_compteur_a_zero(base) -> None:
    from cg.comptes import depot
    from cg.comptes.authentification import ConnexionRefusee, connecter_compte

    depot.creer_utilisateur(base, "ana", "analyste", MDP)
    t = T0
    for _ in range(4):
        t += timedelta(seconds=1)
        with pytest.raises(ConnexionRefusee):
            connecter_compte(base, "ana", "mauvais-mot-de-passe", "10.0.0.1", t)
    connecter_compte(base, "ana", MDP, "10.0.0.1", t + timedelta(seconds=1))
    for _ in range(4):
        t += timedelta(seconds=10)
        with pytest.raises(ConnexionRefusee):
            connecter_compte(base, "ana", "mauvais-mot-de-passe", "10.0.0.1", t)
    assert connecter_compte(base, "ana", MDP, "10.0.0.1", t + timedelta(seconds=1)).jeton


def test_changer_role_revoque_les_sessions(base) -> None:
    from cg.comptes import depot

    uid = depot.creer_utilisateur(base, "rel", "relecteur", MDP)
    jeton = depot.ouvrir_session(base, uid, T0)
    depot.modifier_compte(base, uid, role="analyste")
    etat, compte = depot.lire_session(base, jeton)
    assert compte["role"] == "analyste" and not est_valide(etat, T0 + timedelta(minutes=1))


def test_comptes_connectes_depuis_moins_de_quinze_minutes(base) -> None:
    from cg.comptes import depot

    a = depot.creer_utilisateur(base, "ana", "analyste", MDP)
    r = depot.creer_utilisateur(base, "rel", "relecteur", MDP)
    depot.creer_utilisateur(base, "adm", "administrateur", MDP)
    depot.noter_activite(base, depot.ouvrir_session(base, a, T0), a, T0 + timedelta(minutes=10))
    depot.ouvrir_session(base, r, T0)
    comptes = {c["nom"]: c for c in depot.lister_comptes(base, T0 + timedelta(minutes=20))}
    assert comptes["ana"]["connecte"] and not comptes["rel"]["connecte"] and not comptes["adm"]["connecte"]
    assert "mot_de_passe" not in comptes["ana"]


def test_attribuer_les_contrats_existants(base) -> None:
    from cg.comptes import depot
    from cg.comptes.creer_comptes import attribuer_contrats

    uid = depot.creer_utilisateur(base, "analyste.demo", "analyste", MDP)
    with base.cursor() as c:
        for titre, source in (("a", "import"), ("b", "import"), ("c", "cuad")):
            c.execute("""INSERT INTO contrats (titre, source, mode_extraction, texte_complet, nb_pages)
                         VALUES (%s, %s, 'test', '', 0)""", (titre, source))
    assert attribuer_contrats(base, "analyste.demo") == 2
    with base.cursor() as c:
        c.execute("SELECT titre, proprietaire_id FROM contrats ORDER BY titre")
        assert c.fetchall() == [("a", uid), ("b", uid), ("c", None)]


def test_administrateur_jamais_bloque(base) -> None:
    """Amendement de D-036 : un administrateur peut se connecter même après 5 échecs ; ses échecs sont enregistrés."""
    from cg.comptes import depot
    from cg.comptes.authentification import ConnexionRefusee, connecter_compte

    depot.creer_utilisateur(base, "adm", "administrateur", MDP)
    for k in range(7):
        with pytest.raises(ConnexionRefusee):
            connecter_compte(base, "adm", "mauvais-mot-de-passe", "10.0.0.1", T0 + timedelta(seconds=k))
    assert connecter_compte(base, "adm", MDP, "10.0.0.1", T0 + timedelta(seconds=10)).jeton
    with base.cursor() as c:
        c.execute("SELECT count(*) FROM tentatives_connexion WHERE nom = 'adm' AND NOT reussie")
        assert c.fetchone()[0] == 7
