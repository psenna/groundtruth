"""Retry policy: transient twice, terminal never (spec §12.2).

A local-first design leans on a model server that restarts and OOMs, so retrying
a transient failure earns its keep. Retrying a validator rejection does not — it
fails identically and burns tokens. Classification is delegated entirely to
:func:`groundtruth.errors.is_transient` (#5); there is no second copy of the
taxonomy here.

The policy is applied once, by the worker, wrapping the runner — never scattered
through the pipeline.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime

from ..errors import is_llm_unavailable, is_transient
from ..models import JobRecord, JobState
from ..storage.job_store import JobStore

#: Transient failures retry this many times *after* the first attempt.
DEFAULT_MAX_RETRIES = 2

#: Backoff between attempts while the LLM is unavailable: doubling, capped (§12.2).
UNAVAILABLE_BACKOFF_FIRST_S = 5.0
UNAVAILABLE_BACKOFF_MAX_S = 60.0


@dataclass
class RetryResult[T]:
    value: T | None
    succeeded: bool
    attempts: int
    #: The error string from each failed attempt, in order.
    errors: list[str] = field(default_factory=list)
    #: The exception that ended the sequence (terminal, or the last transient).
    final_error: BaseException | None = None


def run_with_retry[T](
    attempt: Callable[[int], T],
    *,
    max_retries: int = DEFAULT_MAX_RETRIES,
    backoff_base: float = 1.0,
    sleep: Callable[[float], None] = time.sleep,
) -> RetryResult[T]:
    """Run ``attempt(n)`` (1-indexed), retrying only transient failures.

    A terminal failure surfaces immediately, undelayed by backoff. A transient
    failure retries up to ``max_retries`` times with exponentially increasing
    backoff between attempts.
    """
    errors: list[str] = []
    for n in range(1, max_retries + 2):
        try:
            value = attempt(n)
        except Exception as exc:  # classify, then decide whether to retry
            errors.append(str(exc))
            if is_transient(exc) and n <= max_retries:
                sleep(backoff_base * (2 ** (n - 1)))
                continue
            return RetryResult(
                value=None, succeeded=False, attempts=n, errors=errors, final_error=exc
            )
        return RetryResult(value=value, succeeded=True, attempts=n, errors=errors)
    raise AssertionError("unreachable")  # pragma: no cover


def retrying_runner(
    inner: Callable[[str], JobRecord],
    job_store: JobStore,
    *,
    max_retries: int = DEFAULT_MAX_RETRIES,
    backoff_base: float = 1.0,
    sleep: Callable[[float], None] = time.sleep,
    unavailable_timeout_s: float = 0.0,
    clock: Callable[[], float] = time.monotonic,
) -> Callable[[str], JobRecord]:
    """Wrap a runner with the §12.2 retry policy and persist the attempt count.

    ``inner(job_id)`` must **raise** on a retryable (transient) failure and
    otherwise return a terminal :class:`JobRecord` (a terminal failure is a
    returned ``FAILED`` record — it is never retried).

    With ``unavailable_timeout_s > 0`` an unavailable LLM (:func:`is_llm_unavailable`)
    is waited out instead: the whole job is attempted again with a capped backoff
    until it gets past the outage or the timeout runs out. The job stays
    ``RUNNING`` meanwhile, so its vault's queue holds the next job (§4.4).
    """

    def run(job_id: str) -> JobRecord:
        attempts = 0
        errors: list[str] = []
        short_retries = 0
        wait_started: float | None = None
        delay = UNAVAILABLE_BACKOFF_FIRST_S
        while True:
            attempts += 1
            try:
                value = inner(job_id)
            except Exception as exc:  # classify, then decide whether to retry or wait
                if unavailable_timeout_s > 0 and is_llm_unavailable(exc):
                    now = clock()
                    since = None
                    if wait_started is None:
                        wait_started, since = now, datetime.now(UTC)
                    remaining = unavailable_timeout_s - (now - wait_started)
                    if remaining <= 0:
                        return _fail(job_store, job_id, attempts, errors, exc)
                    _mark_waiting(job_store, job_id, since, attempts, str(exc))
                    sleep(min(delay, remaining))
                    delay = min(delay * 2, UNAVAILABLE_BACKOFF_MAX_S)
                    continue
                errors.append(str(exc))
                if is_transient(exc) and short_retries < max_retries:
                    short_retries += 1
                    sleep(backoff_base * (2 ** (short_retries - 1)))
                    continue
                return _fail(job_store, job_id, attempts, errors, exc)
            update: dict[str, object] = {"attempts": attempts, "attempt_errors": errors}
            if wait_started is not None:
                update |= {"llm_unavailable_since": None, "llm_unavailable_error": None}
            return job_store.update(value.model_copy(update=update))

    return run


def _mark_waiting(
    job_store: JobStore, job_id: str, since: datetime | None, attempts: int, error: str
) -> None:
    """Persist the wait on the record so ``GET /jobs/{id}`` and the UI can show it."""
    current = job_store.load(job_id)
    if current is None:
        return
    update: dict[str, object] = {"attempts": attempts, "llm_unavailable_error": error}
    if since is not None:
        update["llm_unavailable_since"] = since
    job_store.update(current.model_copy(update=update))


def _fail(
    job_store: JobStore, job_id: str, attempts: int, errors: list[str], exc: BaseException
) -> JobRecord:
    current = job_store.load(job_id) or JobRecord(id=job_id, vault="")
    base = (
        current if current.state is JobState.RUNNING else current.transitioned_to(JobState.RUNNING)
    )
    failed = base.model_copy(
        update={
            "attempts": attempts,
            "attempt_errors": errors,
            "failure_stage": "retry-exhausted",
            "error": str(exc),
        }
    )
    return job_store.update(failed.transitioned_to(JobState.FAILED))


__all__ = [
    "DEFAULT_MAX_RETRIES",
    "UNAVAILABLE_BACKOFF_FIRST_S",
    "UNAVAILABLE_BACKOFF_MAX_S",
    "RetryResult",
    "retrying_runner",
    "run_with_retry",
]
