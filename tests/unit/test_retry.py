from __future__ import annotations

from pathlib import Path

import pytest

from groundtruth.errors import (
    DirtyWorkingTreeError,
    GitConflictError,
    MalformedLLMOutputError,
    ModelServerConnectionError,
    ReadTimeoutError,
    TransientHTTPError,
    WriteValidationError,
)
from groundtruth.jobs.retry import retrying_runner, run_with_retry
from groundtruth.models import JobRecord, JobState
from groundtruth.storage.job_store import JobStore

TRANSIENT = [
    ModelServerConnectionError("refused"),
    ReadTimeoutError("timeout"),
    TransientHTTPError(503),
]
TERMINAL = [
    WriteValidationError("bad path"),
    GitConflictError("non-ff"),
    DirtyWorkingTreeError("dirty"),
    MalformedLLMOutputError("not json"),
]


class TestRunWithRetry:
    def test_transient_retries_twice_then_fails(self) -> None:
        slept: list[float] = []
        calls = {"n": 0}

        def attempt(_n: int) -> str:
            calls["n"] += 1
            raise TransientHTTPError(503)

        result = run_with_retry(attempt, sleep=slept.append, backoff_base=1.0)
        assert result.succeeded is False
        assert result.attempts == 3  # initial + 2 retries
        assert calls["n"] == 3
        assert len(result.errors) == 3

    def test_backoff_increases_and_is_injectable(self) -> None:
        slept: list[float] = []

        def attempt(_n: int) -> str:
            raise ReadTimeoutError("t")

        run_with_retry(attempt, sleep=slept.append, backoff_base=2.0)
        assert slept == [2.0, 4.0]  # increasing, and nothing actually slept

    @pytest.mark.parametrize("exc", TERMINAL)
    def test_terminal_never_retries(self, exc: Exception) -> None:
        calls = {"n": 0}

        def attempt(_n: int) -> str:
            calls["n"] += 1
            raise exc

        slept: list[float] = []
        result = run_with_retry(attempt, sleep=slept.append)
        assert calls["n"] == 1  # exactly one attempt
        assert slept == []  # surfaced immediately, undelayed
        assert result.final_error is exc

    def test_success_on_retry_two_is_recorded_with_attempt_count(self) -> None:
        def attempt(n: int) -> str:
            if n < 3:
                raise ModelServerConnectionError("restarting")
            return "ok"

        result = run_with_retry(attempt, sleep=lambda _s: None)
        assert result.succeeded is True
        assert result.value == "ok"
        assert result.attempts == 3
        assert len(result.errors) == 2

    def test_first_attempt_success(self) -> None:
        result = run_with_retry(lambda _n: "done", sleep=lambda _s: None)
        assert result.attempts == 1 and result.succeeded


class TestRetryingRunner:
    @pytest.fixture
    def store(self, tmp_path: Path) -> JobStore:
        return JobStore(tmp_path)

    def _seed(self, store: JobStore, job_id: str = "j") -> None:
        store.create(JobRecord(id=job_id, vault="work"))
        store.update(store.load(job_id).transitioned_to(JobState.RUNNING))

    def test_transient_then_success_is_persisted_with_attempts(self, store: JobStore) -> None:
        self._seed(store)
        calls = {"n": 0}

        def inner(job_id: str) -> JobRecord:
            calls["n"] += 1
            if calls["n"] < 3:
                raise TransientHTTPError(502)
            return store.update(store.load(job_id).transitioned_to(JobState.SUCCEEDED))

        run = retrying_runner(inner, store, sleep=lambda _s: None)
        result = run("j")

        assert result.state is JobState.SUCCEEDED
        assert result.attempts == 3
        assert len(result.attempt_errors) == 2
        assert store.load("j").attempts == 3

    def test_terminal_failure_is_one_attempt(self, store: JobStore) -> None:
        self._seed(store)
        calls = {"n": 0}

        def inner(job_id: str) -> JobRecord:
            calls["n"] += 1
            running = store.load(job_id)
            return store.update(
                running.model_copy(update={"failure_stage": "write-validation"}).transitioned_to(
                    JobState.FAILED
                )
            )

        run = retrying_runner(inner, store, sleep=lambda _s: None)
        result = run("j")

        assert result.state is JobState.FAILED
        assert calls["n"] == 1
        assert result.attempts == 1

    def test_exhausted_transient_marks_failed(self, store: JobStore) -> None:
        self._seed(store)

        def inner(job_id: str) -> JobRecord:
            raise ModelServerConnectionError("still down")

        run = retrying_runner(inner, store, sleep=lambda _s: None)
        result = run("j")

        assert result.state is JobState.FAILED
        assert result.attempts == 3
        assert result.failure_stage == "retry-exhausted"
        assert len(result.attempt_errors) == 3


def test_classification_has_no_second_taxonomy() -> None:
    source = (Path(__file__).parents[2] / "src/groundtruth/jobs/retry.py").read_text()
    assert "is_transient" in source
    # no re-listing of transient/terminal error types
    assert "429" not in source and "502" not in source


class _FakeClock:
    """Monotonic seconds that advance only when the runner sleeps."""

    def __init__(self) -> None:
        self.now = 0.0
        self.slept: list[float] = []

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        self.now += seconds


class TestWaitsWhileTheLLMIsUnavailable:
    """§12.2: an ingest waits for a down LLM instead of failing (#174)."""

    @pytest.fixture
    def store(self, tmp_path: Path) -> JobStore:
        return JobStore(tmp_path)

    def _seed(self, store: JobStore, job_id: str = "j") -> None:
        store.create(JobRecord(id=job_id, vault="work"))

    def _start(self, store: JobStore, job_id: str) -> JobRecord:
        job = store.load(job_id)
        if job.state is not JobState.RUNNING:
            job = store.update(job.transitioned_to(JobState.RUNNING))
        return job

    def _down_for(self, store: JobStore, n: int, exc: Exception | None = None):  # type: ignore[no-untyped-def]
        calls = {"n": 0}

        def inner(job_id: str) -> JobRecord:
            calls["n"] += 1
            job = self._start(store, job_id)
            if calls["n"] <= n:
                raise exc or ModelServerConnectionError("could not reach http://llm/v1")
            return store.update(job.transitioned_to(JobState.SUCCEEDED))

        return inner, calls

    def test_a_job_outlasts_an_outage_and_succeeds(self, store: JobStore) -> None:
        self._seed(store)
        clock = _FakeClock()
        inner, calls = self._down_for(store, 6)
        run = retrying_runner(
            inner, store, sleep=clock.sleep, clock=clock, unavailable_timeout_s=3600
        )
        result = run("j")

        assert result.state is JobState.SUCCEEDED
        assert calls["n"] == 7
        assert result.attempts == 7
        assert result.error is None and result.failure_stage is None
        assert result.llm_unavailable_since is None  # no longer waiting
        assert store.load("j").state is JobState.SUCCEEDED

    @pytest.mark.parametrize(
        "exc",
        [
            ModelServerConnectionError("refused"),
            ReadTimeoutError("timed out"),
            TransientHTTPError(502),
            TransientHTTPError(503),
            TransientHTTPError(504),
        ],
    )
    def test_every_unavailability_error_waits(self, store: JobStore, exc: Exception) -> None:
        self._seed(store)
        clock = _FakeClock()
        inner, _ = self._down_for(store, 5, exc)
        run = retrying_runner(
            inner, store, sleep=clock.sleep, clock=clock, unavailable_timeout_s=3600
        )
        assert run("j").state is JobState.SUCCEEDED

    def test_the_backoff_doubles_from_five_seconds_and_is_capped_at_sixty(
        self, store: JobStore
    ) -> None:
        self._seed(store)
        clock = _FakeClock()
        inner, _ = self._down_for(store, 8)
        run = retrying_runner(
            inner, store, sleep=clock.sleep, clock=clock, unavailable_timeout_s=3600
        )
        run("j")
        assert clock.slept == [5.0, 10.0, 20.0, 40.0, 60.0, 60.0, 60.0, 60.0]

    def test_after_the_timeout_the_job_fails_retry_exhausted_with_the_last_error(
        self, store: JobStore
    ) -> None:
        self._seed(store)
        clock = _FakeClock()
        calls = {"n": 0}

        def inner(job_id: str) -> JobRecord:
            calls["n"] += 1
            self._start(store, job_id)
            raise ModelServerConnectionError(f"could not reach llm (try {calls['n']})")

        run = retrying_runner(
            inner, store, sleep=clock.sleep, clock=clock, unavailable_timeout_s=300
        )
        result = run("j")

        assert result.state is JobState.FAILED
        assert result.failure_stage == "retry-exhausted"
        assert result.error == f"could not reach llm (try {calls['n']})"
        assert result.attempts == calls["n"]
        assert sum(clock.slept) <= 300
        assert clock.now >= 300 - 60  # it really waited, about the timeout

    def test_a_zero_timeout_fails_as_other_transient_errors(self, store: JobStore) -> None:
        self._seed(store)
        inner, calls = self._down_for(store, 100)
        run = retrying_runner(inner, store, sleep=lambda _s: None, unavailable_timeout_s=0)
        result = run("j")
        assert result.state is JobState.FAILED
        assert calls["n"] == 3

    def test_a_terminal_error_does_not_wait(self, store: JobStore) -> None:
        self._seed(store)
        clock = _FakeClock()

        def inner(job_id: str) -> JobRecord:
            job = self._start(store, job_id)
            return store.update(
                job.model_copy(update={"failure_stage": "write-validation"}).transitioned_to(
                    JobState.FAILED
                )
            )

        run = retrying_runner(
            inner, store, sleep=clock.sleep, clock=clock, unavailable_timeout_s=3600
        )
        result = run("j")
        assert result.failure_stage == "write-validation"
        assert clock.slept == []

    def test_a_rate_limit_keeps_the_short_retry_path(self, store: JobStore) -> None:
        self._seed(store)
        clock = _FakeClock()
        inner, calls = self._down_for(store, 100, TransientHTTPError(429))
        run = retrying_runner(
            inner, store, sleep=clock.sleep, clock=clock, unavailable_timeout_s=3600
        )
        result = run("j")
        assert result.state is JobState.FAILED
        assert calls["n"] == 3

    def test_the_record_shows_the_wait_while_it_lasts(self, store: JobStore) -> None:
        self._seed(store)
        clock = _FakeClock()
        seen: list[JobRecord] = []

        def sleep(seconds: float) -> None:
            seen.append(store.load("j"))
            clock.sleep(seconds)

        inner, _ = self._down_for(store, 3)
        run = retrying_runner(inner, store, sleep=sleep, clock=clock, unavailable_timeout_s=3600)
        run("j")

        assert [r.state for r in seen] == [JobState.RUNNING] * 3
        assert [r.attempts for r in seen] == [1, 2, 3]
        assert all(r.llm_unavailable_since is not None for r in seen)
        assert len({r.llm_unavailable_since for r in seen}) == 1  # since the first failure
        assert all("could not reach" in (r.llm_unavailable_error or "") for r in seen)
        # a long outage does not grow the record by one entry per attempt
        assert all(r.attempt_errors == [] for r in seen)
