"""Plain helper functions shared by tests (fixtures live in conftest.py)."""

from uuid import UUID

from psycopg.rows import DictRow
from psycopg.types.json import Jsonb

from pg_job_queue.types_ import DBConn


def insert_job(db_conn: DBConn, payload: object = None, job_type: str = "sleep") -> DictRow:
    """Insert a job directly with SQL, bypassing the API and all validation.

    Defaults to a valid 0.1s sleep job. Pass any type/payload to simulate bad data
    (a manual edit, or an older/newer API).
    """
    row = db_conn.execute(
        "INSERT INTO jobs (type, payload) VALUES (%s, %s) RETURNING *",
        (job_type, Jsonb({"seconds": 0.1} if payload is None else payload)),
    ).fetchone()
    assert row is not None  # INSERT ... RETURNING always returns the row
    return row


def get_job(db_conn: DBConn, job_id: UUID) -> DictRow:
    row = db_conn.execute("SELECT * FROM jobs WHERE id = %s", (job_id,)).fetchone()
    assert row is not None
    return row
