"""Pure unit tests: our own logic in job types and dispatch, no database.

Validation rules themselves (e.g. Field bounds) are Pydantic's job and are not
re-tested here; that the API applies them is covered in test_api.py.
"""

from typing import get_args

import pytest
from pydantic import ValidationError

from pg_job_queue.jobs import REGISTRY, SleepJob, SleepPayload, run_sleep
from pg_job_queue.worker import run_job


def test_run_sleep_returns_seconds_slept() -> None:
    assert run_sleep(SleepPayload(seconds=0)) == {"slept": 0}


def test_registry_types_match_submission_literal() -> None:
    # Every type the API accepts must have a handler in the worker.
    assert set(get_args(SleepJob.model_fields["type"].annotation)) <= set(REGISTRY)


class TestRunJob:
    def test_dispatches_to_handler(self) -> None:
        assert run_job({"type": "sleep", "payload": {"seconds": 0}}) == {"slept": 0}

    def test_unknown_type_raises(self) -> None:
        with pytest.raises(KeyError):
            run_job({"type": "nope", "payload": {}})

    def test_invalid_payload_raises(self) -> None:
        with pytest.raises(ValidationError):
            run_job({"type": "sleep", "payload": {"seconds": "abc"}})
