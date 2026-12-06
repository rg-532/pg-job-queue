"""M1: a submitted job is picked up by the worker and finishes."""

import psycopg
from fastapi.testclient import TestClient
from psycopg.rows import DictRow

from pg_job_queue.worker import process_one


def test_submitted_sleep_job_runs_to_done(api: TestClient, db_conn: psycopg.Connection[DictRow]) -> None:
    # Submit
    response = api.post("/jobs", json={"type": "sleep", "payload": {"seconds": 0.1}})
    assert response.status_code == 202
    job_id = response.json()["id"]
    assert api.get(f"/jobs/{job_id}").json()["status"] == "queued"

    # One worker iteration
    assert process_one(db_conn) is True

    # Finished, with a result
    job = api.get(f"/jobs/{job_id}").json()
    assert job["status"] == "done"
    assert job["attempts"] == 1
    assert job["result"] == {"slept": 0.1}
    assert job["last_error"] is None

    # Queue is now empty
    assert process_one(db_conn) is False
