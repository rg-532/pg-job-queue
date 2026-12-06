"""Worker logic against a real database, in-process via process_one (no worker process)."""

import pytest
from helpers import DBConn, get_job, insert_job

from pg_job_queue.worker import process_one


@pytest.mark.parametrize(
    ("job_type", "payload", "error_name"),
    [
        pytest.param("sleep", {"seconds": "abc"}, "ValidationError", id="invalid-payload"),
        pytest.param("nope", {}, "KeyError", id="unknown-type"),
    ],
)
def test_bad_job_from_db_is_marked_failed(db_conn: DBConn, job_type: str, payload: object, error_name: str) -> None:
    job = insert_job(db_conn, payload, job_type)

    assert process_one(db_conn) is True

    row = get_job(db_conn, job["id"])
    assert row["status"] == "failed"
    assert row["attempts"] == 1
    assert row["result"] is None
    assert row["last_error"].startswith(error_name)
