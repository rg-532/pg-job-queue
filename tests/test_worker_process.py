"""Real worker process tests: the program starts, picks up jobs (FR4), survives bad data and shuts down cleanly."""

import os
import signal
import subprocess
import sys
import time
from collections.abc import Callable, Iterable, Iterator
from uuid import UUID

import pytest
from helpers import DBConn, get_job, insert_job

Worker = subprocess.Popen[bytes]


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
        status = get_job(db_conn, job_id)["status"]
        if status == expected:
            return
        for worker in workers:
            if worker.poll() is not None:
                pytest.fail(f"Worker exited with code {worker.returncode} while waiting (job status: {status!r}).")
        time.sleep(interval)
    pytest.fail(f"Job {job_id} has status {status!r}, expected {expected!r} within {timeout}s.")


def test_new_worker_picks_up_existing_job(
    db_conn: DBConn,
    start_worker: Callable[[], Worker],
) -> None:
    job = insert_job(db_conn)
    worker = start_worker()

    poll_for_status(db_conn, job["id"], "done", workers=[worker])


def test_existing_worker_picks_up_new_job(
    db_conn: DBConn,
    start_worker: Callable[[], Worker],
) -> None:
    worker = start_worker()
    # Give the worker time to start and reach its idle polling loop, so the job
    # really arrives while it's waiting rather than before its first check.
    time.sleep(1)
    assert worker.poll() is None, "worker exited during startup"

    job = insert_job(db_conn)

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
) -> None:
    job = insert_job(db_conn, {"seconds": 1.5})
    worker = start_worker()
    poll_for_status(db_conn, job["id"], "running", workers=[worker])

    worker.send_signal(signal.SIGTERM)

    assert worker.wait(timeout=5) == 0
    assert get_job(db_conn, job["id"])["status"] == "done"


def test_worker_survives_bad_job_and_processes_the_next(
    db_conn: DBConn,
    start_worker: Callable[[], Worker],
) -> None:
    bad = insert_job(db_conn, {"seconds": "abc"})
    good = insert_job(db_conn)  # queued behind the bad one
    worker = start_worker()

    poll_for_status(db_conn, bad["id"], "failed", workers=[worker])
    poll_for_status(db_conn, good["id"], "done", workers=[worker])
    assert worker.poll() is None, "worker should still be running"
