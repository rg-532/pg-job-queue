"""HTTP API: submit jobs and look them up.

Run with: uvicorn pg_job_queue.api:app
"""

from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.responses import RedirectResponse
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool
from pydantic import BaseModel

from pg_job_queue.db import database_url
from pg_job_queue.jobs import JobSubmission
from pg_job_queue.types_ import DBConn, JSONDict

JobStatus = Literal["queued", "running", "done", "failed"]


class JobAccepted(BaseModel):
    id: UUID
    status: JobStatus


class JobView(BaseModel):
    id: UUID
    type: str
    payload: JSONDict
    status: JobStatus
    attempts: int
    result: JSONDict | None
    last_error: str | None
    created_at: datetime
    updated_at: datetime


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # One connection pool for the whole app, opened at startup, closed at shutdown.
    with ConnectionPool(
        database_url(),
        connection_class=DBConn,
        kwargs={"row_factory": dict_row},
    ) as pool:
        app.state.pool = pool
        yield


app = FastAPI(title="pg-job-queue", lifespan=lifespan)


def get_conn() -> Iterator[DBConn]:
    # Borrow a pooled connection per request; commits on success, rolls back on error.
    with app.state.pool.connection() as conn:
        yield conn


# FastAPI dependency: a pooled connection per request.
ConnDep = Annotated[DBConn, Depends(get_conn)]


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse(url="/docs")


@app.post("/jobs", status_code=status.HTTP_202_ACCEPTED, response_model=JobAccepted)
def submit_job(job: JobSubmission, conn: ConnDep):
    row = conn.execute(
        "INSERT INTO jobs (type, payload) VALUES (%s, %s) RETURNING id, status",
        (job.type, Jsonb(job.payload.model_dump())),
    ).fetchone()
    return row


@app.get("/jobs/{job_id}", response_model=JobView)
def get_job(job_id: UUID, conn: ConnDep):
    row = conn.execute("SELECT * FROM jobs WHERE id = %s", (job_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    return row
