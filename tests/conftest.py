"""Shared fixtures: one real Postgres (Testcontainers) per test session."""

from collections.abc import Iterator
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg.rows import DictRow, dict_row
from testcontainers.community.postgres import PostgresContainer

SCHEMA = Path(__file__).parent.parent / "db" / "create_tables.sql"


@pytest.fixture(scope="session")
def database_url() -> Iterator[str]:
    """Start Postgres once for the whole session and apply the same schema Compose uses."""
    with PostgresContainer("postgres:18", driver=None) as container:
        url = container.get_connection_url()
        with psycopg.connect(url, autocommit=True) as conn:
            conn.execute(SCHEMA.read_bytes())
        yield url


@pytest.fixture(autouse=True)
def _env_and_cleanup(database_url: str, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Point the app at the test database, and empty it after every test."""
    monkeypatch.setenv("DATABASE_URL", database_url)
    yield
    with psycopg.connect(database_url, autocommit=True) as conn:
        conn.execute("TRUNCATE jobs")


@pytest.fixture
def api() -> Iterator[TestClient]:
    """The FastAPI app, called in-process (no server). Entering the client runs startup/shutdown."""
    from pg_job_queue.api import app

    with TestClient(app) as client:
        yield client


@pytest.fixture
def db_conn(database_url: str) -> Iterator[psycopg.Connection[DictRow]]:
    """A connection configured like the worker's own."""
    with psycopg.Connection[DictRow].connect(database_url, row_factory=dict_row, autocommit=True) as conn:
        yield conn
