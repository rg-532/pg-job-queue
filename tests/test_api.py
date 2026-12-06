"""API tests: submitting a job stores it correctly (FR1, FR2) and it can be fetched (FR3)."""

import httpx2
import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg.rows import DictRow

DBConn = psycopg.Connection[DictRow]


@pytest.fixture
def posted_job(api: TestClient) -> httpx2.Response:
    response = api.post("/jobs", json={"type": "sleep", "payload": {"seconds": 0.1}})
    assert response.status_code == 202, "API POST call to `/jobs` failed"
    return response


def test_submitted_job_returns_success(posted_job: httpx2.Response) -> None:
    assert posted_job.status_code == 202


def test_submitted_job_is_fetchable_via_api(api: TestClient, posted_job: httpx2.Response) -> None:
    job_id = posted_job.json()["id"]
    assert api.get(f"/jobs/{job_id}").json()["status"] == "queued"


@pytest.fixture
def job_in_db(posted_job: httpx2.Response, db_conn: DBConn) -> DictRow | None:
    job_id = posted_job.json()["id"]
    return db_conn.execute("SELECT * FROM jobs WHERE id = %s", (job_id,)).fetchone()


def test_submitted_job_in_db(posted_job: httpx2.Response, job_in_db: DictRow | None) -> None:
    job_id = posted_job.json()["id"]
    assert job_in_db is not None
    assert str(job_in_db["id"]) == job_id  # the DB returns a UUID, the API a string
    # Determined by the request
    assert job_in_db["type"] == "sleep"
    assert job_in_db["payload"] == {"seconds": 0.1}
    # Initial state of a new job
    assert job_in_db["status"] == "queued"
    assert job_in_db["attempts"] == 0
    assert job_in_db["result"] is None
    assert job_in_db["last_error"] is None
