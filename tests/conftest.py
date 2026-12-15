"""Fixtures partagées des tests.

``base_test`` crée une **base PostgreSQL temporaire** (même schéma que l'application : tous les scripts de
``db/init/``), dans le conteneur de développement, et la supprime à la fin des tests. La vraie base n'est
jamais touchée. Les tests qui l'utilisent sont ignorés (« skip ») si la base ne répond pas.
"""

import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def base_test() -> Iterator[dict[str, str]]:
    """Configuration de connexion vers une base temporaire, créée pour la session de tests."""
    psycopg = pytest.importorskip("psycopg")
    from cg.stockage.connexion import connecter, lire_configuration

    configuration = lire_configuration()
    try:
        with connecter(configuration) as admin:
            nom = f"cg_test_{uuid.uuid4().hex[:8]}"
            admin.execute(f'CREATE DATABASE "{nom}"')
    except (KeyError, psycopg.OperationalError) as erreur:
        pytest.skip(f"Base indisponible : {erreur}")
    configuration_test = {**configuration, "POSTGRES_DB": nom}
    try:
        with connecter(configuration_test) as c:
            for script in sorted((RACINE / "db" / "init").glob("*.sql")):
                c.execute(script.read_text(encoding="utf-8"))
        yield configuration_test
    finally:
        with connecter(configuration) as admin:
            admin.execute(f'DROP DATABASE IF EXISTS "{nom}" WITH (FORCE)')


@pytest.fixture
def base(base_test: dict[str, str]):
    """Connexion à la base temporaire, vidée après chaque test."""
    from cg.stockage.connexion import connecter

    with connecter(base_test) as c:
        yield c
        c.execute("TRUNCATE utilisateurs, sessions, tentatives_connexion, contrats, executions, revues, "
                  "decisions_revue RESTART IDENTITY CASCADE")
