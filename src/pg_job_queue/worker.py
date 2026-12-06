"""Worker: repeatedly take the oldest queued job, run it, record the result.

Run with: python -m pg_job_queue.worker
"""

import logging
import signal
import time
from typing import Any

import psycopg
from psycopg.rows import DictRow, dict_row
from psycopg.types.json import Jsonb

from pg_job_queue.db import database_url
from pg_job_queue.jobs import REGISTRY

log = logging.getLogger("pg_job_queue.worker")

POLL_INTERVAL_SECONDS = 1.0


def claim_next_job(conn: psycopg.Connection[DictRow]) -> dict[str, Any] | None:
    """Mark the oldest queued job as running and return it (None if the queue is empty)."""
    with conn.transaction():
        return conn.execute(
            """
            UPDATE jobs
            SET status = 'running', attempts = attempts + 1
            WHERE id = (
                SELECT id FROM jobs
                WHERE status = 'queued'
                ORDER BY created_at
                LIMIT 1
            )
            RETURNING id, type, payload
            """
        ).fetchone()


def run_job(job: dict[str, Any]) -> dict[str, Any]:
    job_type = REGISTRY[job["type"]]
    payload = job_type.payload_model.model_validate(job["payload"])
    return job_type.handler(payload)


def finish_job(conn: psycopg.Connection[DictRow], job_id, result: dict[str, Any]) -> None:
    with conn.transaction():
        conn.execute(
            "UPDATE jobs SET status = 'done', result = %s WHERE id = %s",
            (Jsonb(result), job_id),
        )


def fail_job(conn: psycopg.Connection[DictRow], job_id, error: str) -> None:
    with conn.transaction():
        conn.execute(
            "UPDATE jobs SET status = 'failed', last_error = %s WHERE id = %s",
            (error, job_id),
        )


def process_one(conn: psycopg.Connection[DictRow]) -> bool:
    """Claim and run a single job. Returns False if there was nothing to do."""
    job = claim_next_job(conn)
    if job is None:
        return False

    log.info("running job %s (%s)", job["id"], job["type"])
    try:
        result = run_job(job)
    except Exception as exc:
        log.exception("job %s failed", job["id"])
        fail_job(conn, job["id"], f"{type(exc).__name__}: {exc}")
    else:
        finish_job(conn, job["id"], result)
        log.info("job %s done", job["id"])
    return True


def main() -> None:
    # TODO - refactor logging infrastructure to use your own loggers.
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    # Stop the loop cleanly on Ctrl+C / `docker compose stop` (SIGTERM).
    stopping = False

    def request_stop(signum, frame):
        nonlocal stopping
        stopping = True
        log.info("stop requested, finishing current job")

    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)

    with psycopg.Connection[DictRow].connect(database_url(), row_factory=dict_row, autocommit=True) as conn:
        log.info("worker started")
        while not stopping:
            if not process_one(conn):
                time.sleep(POLL_INTERVAL_SECONDS)
    log.info("worker stopped")


if __name__ == "__main__":
    main()
