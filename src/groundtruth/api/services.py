"""Service wiring shared by the API routers (adapter support, not business logic).

Ties the registry, config, job store, source index, per-vault queue and the ingest
pipeline together so the routers stay thin.
"""

from __future__ import annotations

import os
import uuid
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..config import VaultConfig, load_vault_config
from ..ingest.pipeline import IngestPipeline
from ..ingest.schema import SchemaError, load_schema, write_schema
from ..jobs.queue import JobQueue
from ..jobs.retry import retrying_runner
from ..llm.client import LLMClient
from ..models import AnswerResult, JobRecord, JobState, Note, Refusal, TokenCounts, Vault
from ..observability import LLMCallLog, LLMLogInfo, LoggingLLMClient
from ..recovery.agent import recover
from ..recovery.grounding import check_grounding
from ..retrieval.agent import AgentStatus
from ..storage.git import GitRepo
from ..storage.job_store import JobStore
from ..storage.notes import NoteNotFoundError, NoteRepository
from ..storage.paths import UnsafePathError
from ..storage.registry import VaultRegistry
from ..storage.source_index import SourceIndex
from .errors import problem


@dataclass
class _PendingIngest:
    vault: Vault
    text: str
    source_label: str


@dataclass
class Services:
    state_dir: str
    registry: VaultRegistry
    job_store: JobStore
    source_index: SourceIndex
    cli_config: Path | None = None
    environ: Mapping[str, str] = field(default_factory=lambda: dict(os.environ))
    client_override: Any = None  # a stand-in LLM client for tests
    #: LLM prompt/response logging to <state-dir>/llm/<job-id>.jsonl (ingest jobs) and
    #: <state-dir>/llm/query-<id>.jsonl (queries). Off by default (§12.4).
    llm_logging: bool = False
    #: HTTP timeout (seconds) for every LLM call — see GlobalConfig.llm_timeout_s.
    llm_timeout_s: float = 60.0
    #: How long an ingest waits for a down LLM — see GlobalConfig.llm_unavailable_timeout_s.
    llm_unavailable_timeout_s: float = 86400.0

    _pending: dict[str, _PendingIngest] = field(default_factory=dict, init=False)
    queue: JobQueue = field(init=False)
    pipeline: IngestPipeline = field(init=False)

    def __post_init__(self) -> None:
        self.pipeline = IngestPipeline(
            state_dir=self.state_dir, job_store=self.job_store, source_index=self.source_index
        )
        runner = retrying_runner(
            self._run_job,
            self.job_store,
            unavailable_timeout_s=self.llm_unavailable_timeout_s,
        )
        self.queue = JobQueue(self.job_store, runner)

    # --- ingest ------------------------------------------------------------

    def submit_ingest(
        self, vault_name: str, text: str, source_label: str, *, wait: bool, timeout: float
    ) -> JobRecord | str:
        vault = self.registry.get(vault_name)
        if vault is None:
            problem(422, f"vault {vault_name!r} is not registered")

        job_id = uuid.uuid4().hex
        self.job_store.create(JobRecord(id=job_id, vault=vault_name, source_label=source_label))
        self._pending[job_id] = _PendingIngest(vault=vault, text=text, source_label=source_label)
        self.queue.submit(vault_name, job_id)

        if not wait:
            return job_id
        try:
            return self.queue.wait(job_id, timeout=timeout)
        except TimeoutError:
            return job_id  # degrade to returning the id (spec §10.1)

    def get_job(self, job_id: str) -> JobRecord:
        record = self.job_store.load(job_id)
        if record is None:
            problem(404, f"no job {job_id!r}")
        return record

    def list_recent_jobs(self, limit: int = 100) -> list[JobRecord]:
        return self.job_store.list_recent(limit)

    # --- read surface ----------------------------------------------------

    def _vault_and_config(self, vault_name: str) -> tuple[Vault, VaultConfig]:
        vault = self.registry.get(vault_name)
        if vault is None:
            problem(422, f"vault {vault_name!r} is not registered")
        config = load_vault_config(
            vault.name,
            cli_config=self.cli_config,
            environ=self.environ,
            repo_root=vault.repo_root,
        )
        return vault, config

    def query(self, vault_name: str, question: str) -> AnswerResult | Refusal:
        return self.query_with_log(vault_name, question)[0]

    def query_with_log(
        self, vault_name: str, question: str
    ) -> tuple[AnswerResult | Refusal, str | None]:
        """:meth:`query` plus the id of its LLM call log (``None`` when logging is off)."""
        vault, config = self._vault_and_config(vault_name)
        client = self.client_override or LLMClient(
            config.models, environ=self.environ, timeout=self.llm_timeout_s
        )
        query_id = f"query-{uuid.uuid4().hex}"
        if self.llm_logging:
            client = LoggingLLMClient(
                client, LLMCallLog(self.state_dir, enabled=True), query_id, vault=vault.name
            )
        outcome = recover(vault, question, client, limits=config.limits, query_id=query_id)
        log_id = query_id if self.llm_logging else None
        usage = {"answer": TokenCounts.from_usage(outcome.usage)}

        if outcome.status is AgentStatus.EXHAUSTED:
            return Refusal(reason="budget_exhausted", token_usage=usage), log_id
        if outcome.status is AgentStatus.FAILED:
            problem(503, "the recovery agent failed to run")

        answer = AnswerResult(text=outcome.final_text or "", citations=[], token_usage=usage)
        # The grounding check runs on every query path; there is no way past it.
        return check_grounding(answer, vault), log_id

    # --- debug: LLM call logs (§10.1, §12.4) -------------------------------

    def _llm_log(self) -> LLMCallLog:
        if not self.llm_logging:
            problem(404, "llm_logging is off: LLM call logs are not recorded")
        return LLMCallLog(self.state_dir, enabled=True)

    def list_llm_logs(self, limit: int) -> list[LLMLogInfo]:
        return self._llm_log().list_logs(limit=limit)

    def llm_log_path(self, log_id: str) -> Path:
        log = self._llm_log()
        try:
            path = log.path_for(log_id)
        except ValueError:
            problem(400, "invalid LLM log id")
        if not path.is_file():
            problem(404, f"no LLM log {log_id!r}")
        return path

    def list_notes(
        self, vault_name: str, *, tag: str | None = None, path_prefix: str | None = None
    ) -> list[Note]:
        vault, _ = self._vault_and_config(vault_name)
        notes = NoteRepository(vault.vault_dir).list_notes(tag=tag)
        if path_prefix:
            notes = [n for n in notes if n.path.startswith(path_prefix)]
        return notes

    def read_note(self, vault_name: str, path: str) -> Note:
        vault, _ = self._vault_and_config(vault_name)
        try:
            return NoteRepository(vault.vault_dir).read(path)
        except UnsafePathError:
            problem(400, "note path is not allowed")
        except NoteNotFoundError:
            problem(404, f"no note at {path!r}")

    def read_schema(self, vault_name: str) -> str:
        vault, _ = self._vault_and_config(vault_name)
        try:
            return load_schema(vault.vault_dir).raw
        except SchemaError as exc:
            problem(422, str(exc))

    def list_vaults(self) -> list[Vault]:
        return self.registry.list_vaults()

    def update_schema(self, vault_name: str, markdown: str, rationale: str) -> None:
        """The only write path to schema.md anywhere (ADR-12). Gated by allow_schema_writes."""
        vault, config = self._vault_and_config(vault_name)
        write_schema(vault.vault_dir, markdown, allowed=config.allow_schema_writes)
        GitRepo(vault.repo_root).commit_paths(
            [f"{vault.name}/schema.md"], f"schema({vault.name}): {rationale}"
        )

    # --- internals ---------------------------------------------------------

    def _run_job(self, job_id: str) -> JobRecord:
        pending = self._pending.get(job_id)
        if pending is None:  # e.g. re-queued after a restart with no in-memory request
            return self._orphan_fail(job_id)
        config = load_vault_config(
            pending.vault.name,
            cli_config=self.cli_config,
            environ=self.environ,
            repo_root=pending.vault.repo_root,
        )
        client = self.client_override or LLMClient(
            config.models, environ=self.environ, timeout=self.llm_timeout_s
        )
        if self.llm_logging:
            client = LoggingLLMClient(
                client,
                LLMCallLog(self.state_dir, enabled=True),
                job_id,
                vault=pending.vault.name,
            )
        try:
            return self.pipeline.run(
                job_id=job_id,
                vault=pending.vault,
                text=pending.text,
                source_label=pending.source_label,
                config=config,
                client=client,
            )
        finally:
            self._pending.pop(job_id, None)

    def _orphan_fail(self, job_id: str) -> JobRecord:
        record = self.job_store.load(job_id)
        if record is None:
            return JobRecord(id=job_id, vault="", state=JobState.FAILED)
        base = (
            record if record.state is JobState.RUNNING else record.transitioned_to(JobState.RUNNING)
        )
        failed = base.model_copy(
            update={"failure_stage": "restart", "error": "ingest request was lost on restart"}
        )
        return self.job_store.update(failed.transitioned_to(JobState.FAILED))


__all__ = ["Services"]
