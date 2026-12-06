"""Job types: what each one accepts (payload model) and what it does (handler).

The API uses the payload models to validate submissions; the worker uses the
registry to find the handler for a job's type.
"""

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal

from pydantic import BaseModel, Field

# --- sleep -------------------------------------------------------------------
from pg_job_queue.types_ import JSONDict


class SleepPayload(BaseModel):
    seconds: float = Field(ge=0, le=600, description="How long to sleep, in seconds.")


class SleepJob(BaseModel):
    type: Literal["sleep"]
    payload: SleepPayload


def run_sleep(payload: SleepPayload) -> JSONDict:
    time.sleep(payload.seconds)
    return {"slept": payload.seconds}


# --- registry ----------------------------------------------------------------

# Request body for POST /jobs. With more job types this becomes a discriminated
# union on "type", e.g. Annotated[SleepJob | EmailJob, Field(discriminator="type")].
JobSubmission = SleepJob


@dataclass(frozen=True)
class JobType:
    """Dataclass encapsulating the model and callable for a job.

    Parameters:
        payload_model: The BaseModel holding the parameters of the job.
        handler: The callable executing the job by its payload.
    """

    payload_model: type[BaseModel]
    handler: Callable[[Any], JSONDict]


REGISTRY: dict[str, JobType] = {
    "sleep": JobType(payload_model=SleepPayload, handler=run_sleep),
}
