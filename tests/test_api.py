"""API tests: submitting a job stores it correctly (FR1, FR2) and it can be fetched (FR3)."""

import httpx2
import pytest
from fastapi.testclient import TestClient
from helpers import DBConn
from psycopg.rows import DictRow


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


def count_jobs(db_conn: DBConn) -> int:
    row = db_conn.execute("SELECT count(*) AS n FROM jobs").fetchone()
    assert row is not None
    return row["n"]


@pytest.mark.parametrize(
    "body",
    [
        pytest.param({"type": "nope", "payload": {"seconds": 1}}, id="unknown-type"),
        pytest.param({"type": "sleep", "payload": {"seconds": -1}}, id="out-of-range"),
        pytest.param({"type": "sleep", "payload": {"seconds": "abc"}}, id="wrong-value-type"),
        pytest.param({"type": "sleep", "payload": {}}, id="missing-field"),
        pytest.param({"type": "sleep"}, id="missing-payload"),
    ],
)
def test_invalid_submission_is_rejected_and_not_stored(api: TestClient, db_conn: DBConn, body: dict) -> None:
    response = api.post("/jobs", json=body)

    assert response.status_code == 422
    assert count_jobs(db_conn) == 0


def test_unknown_job_id_returns_404(api: TestClient) -> None:
    response = api.get("/jobs/00000000-0000-0000-0000-000000000000")

    assert response.status_code == 404


def test_malformed_job_id_is_rejected(api: TestClient) -> None:
    assert api.get("/jobs/not-a-uuid").status_code == 422
