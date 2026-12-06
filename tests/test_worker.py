"""Worker tests against a real worker process: pick-up (FR4) and graceful shutdown."""

import os
import signal
import subprocess
import sys
import time
from collections.abc import Callable, Iterable, Iterator
from uuid import UUID

import psycopg
import pytest
from psycopg.rows import DictRow
from psycopg.types.json import Jsonb

Worker = subprocess.Popen[bytes]
DBConn = psycopg.Connection[DictRow]


@pytest.fixture
def start_worker(database_url: str) -> Iterator[Callable[[], Worker]]:
    """Factory: start real worker processes on demand; all are killed after the test."""
    created: list[Worker] = []

    def _starter() -> Worker:
        worker = subprocess.Popen(
            [sys.executable, "-m", "pg_job_queue.worker"],
            env={**os.environ, "DATABASE_URL": database_url},
        )
        created.append(worker)
        return worker

    yield _starter

    for worker in created:
        worker.kill()
        worker.wait()


@pytest.fixture
def add_job_to_db(db_conn: DBConn) -> Callable[[float], DictRow]:
    """Insert a sleep job directly with SQL, so worker tests don't depend on the API."""

    def _adder(duration: float) -> DictRow:
        row = db_conn.execute(
            "INSERT INTO jobs (type, payload) VALUES (%s, %s) RETURNING *",
            ("sleep", Jsonb({"seconds": duration})),
        ).fetchone()
        assert row is not None  # INSERT ... RETURNING always returns the row
        return row

    return _adder


def get_job_status(db_conn: DBConn, job_id: UUID) -> str | None:
    row = db_conn.execute("SELECT status FROM jobs WHERE id = %s", (job_id,)).fetchone()
    return row["status"] if row else None


def poll_for_status(
    db_conn: DBConn,
    job_id: UUID,
    expected: str,
    *,
    workers: Iterable[Worker] = (),
    timeout: float = 5.0,
    interval: float = 0.1,
) -> None:
    """Poll until the job has the expected status. Fail early if a worker process died."""
    deadline = time.monotonic() + timeout
    status = None
    while time.monotonic() < deadline:
        status = get_job_status(db_conn, job_id)
        if status == expected:
            return
        for worker in workers:
            if worker.poll() is not None:
                pytest.fail(f"Worker exited with code {worker.returncode} while waiting (job status: {status!r}).")
        time.sleep(interval)
    pytest.fail(f"Job {job_id} has status {status!r}, expected {expected!r} within {timeout}s.")


def test_new_worker_picks_up_existing_job(
    db_conn: DBConn,
    add_job_to_db: Callable[[float], DictRow],
    start_worker: Callable[[], Worker],
) -> None:
    job = add_job_to_db(0.1)
    worker = start_worker()

    poll_for_status(db_conn, job["id"], "done", workers=[worker])


def test_existing_worker_picks_up_new_job(
    db_conn: DBConn,
    start_worker: Callable[[], Worker],
    add_job_to_db: Callable[[float], DictRow],
) -> None:
    worker = start_worker()
    # Give the worker time to start and reach its idle polling loop, so the job
    # really arrives while it's waiting rather than before its first check.
    time.sleep(1)
    assert worker.poll() is None, "worker exited during startup"

    job = add_job_to_db(0.1)

    poll_for_status(db_conn, job["id"], "done", workers=[worker])


def test_idle_worker_stops_cleanly_on_sigterm(start_worker: Callable[[], Worker]) -> None:
    worker = start_worker()
    time.sleep(1)  # let it reach the idle polling loop
    assert worker.poll() is None, "worker exited during startup"

    worker.send_signal(signal.SIGTERM)

    assert worker.wait(timeout=3) == 0


def test_worker_finishes_current_job_before_stopping(
    db_conn: DBConn,
    start_worker: Callable[[], Worker],
    add_job_to_db: Callable[[float], DictRow],
) -> None:
    job = add_job_to_db(1.5)
    worker = start_worker()
    poll_for_status(db_conn, job["id"], "running", workers=[worker])

    worker.send_signal(signal.SIGTERM)

    assert worker.wait(timeout=5) == 0
    assert get_job_status(db_conn, job["id"]) == "done"
