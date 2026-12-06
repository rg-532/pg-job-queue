"""Pure unit tests: job types and dispatch, no database."""

from typing import get_args

import pytest
from pydantic import ValidationError

from pg_job_queue.jobs import REGISTRY, SleepJob, SleepPayload, run_sleep
from pg_job_queue.worker import run_job


class TestSleepPayload:
    @pytest.mark.parametrize("seconds", [0, 0.5, 600])
    def test_accepts_range(self, seconds: float) -> None:
        assert SleepPayload(seconds=seconds).seconds == seconds

    @pytest.mark.parametrize("seconds", [-0.1, 600.1, "abc", None])
    def test_rejects_out_of_range_or_wrong_type(self, seconds: object) -> None:
        with pytest.raises(ValidationError):
            SleepPayload.model_validate({"seconds": seconds})

    def test_rejects_missing_seconds(self) -> None:
        with pytest.raises(ValidationError):
            SleepPayload.model_validate({})


class TestSleepJob:
    def test_rejects_other_type(self) -> None:
        with pytest.raises(ValidationError):
            SleepJob.model_validate({"type": "nope", "payload": {"seconds": 1}})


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
