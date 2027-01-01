"""Ingest pipeline orchestrator (spec §7 end to end).

Assembles the ingestion sequence with all-or-nothing semantics. This module is
**orchestration only** - every step's logic lives in issues #8..#22. The stage
order is exactly §7:

    clean-tree -> dedup -> pull -> retrieve -> LLM -> validate -> archive
    -> stage -> commit -> push -> result

Rollback (``git reset --hard`` + ``git clean -fd``) runs on failure at any stage
**after** the clean-tree precondition passed (invariants 5 and 7, ADR-4). It is
never run before that check, because on a dirty tree it would destroy unsaved
edits.
"""

from __future__ import annotations

import re
import time
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field, replace
from datetime import date
from pathlib import Path
from typing import Any

from ..config import VaultConfig
from ..errors import GitConflictError, GroundtruthError, MalformedLLMOutputError, is_transient
from ..llm.client import LLMResponse
from ..models import (
    AgentRunStats,
    JobRecord,
    JobState,
    Note,
    NoteFrontmatter,
    SourceRecord,
    TokenCounts,
    Vault,
)
from ..observability import log_stage
from ..retrieval.agent import AgentOutcome, AgentStatus, run_agent
from ..retrieval.budget import Budget, BudgetLimits
from ..retrieval.shortlist import Candidate, rank_notes, render_shortlist
from ..retrieval.tools import ReadOnlyTools
from ..storage.git import GitPushError, GitRepo
from ..storage.job_store import JobStore
from ..storage.notes import NoteRepository
from ..storage.source_index import SourceIndex
from .archive import set_commit_sha, write_archive
from .commit_message import format_commit_message
from .dedup import check_dedup, content_hash, mark_deduped
from .links import check_links, downgrade_links, extract_links
from .prompts import (
    ORGANIZE,
    REDUCE,
    TAG,
    TagOutput,
    parse_reduced_items,
    parse_tag_output,
    render_prompt,
)
from .schema import Schema, load_schema
from .validator import ValidationRejectionError, validate
from .vocabulary import derive_vocabulary
from .write_tools import PendingNote, PendingWrites, WriteTools

_SURVEY_INSTRUCTION = (
    "You are surveying an Obsidian vault to find the notes that the text below "
    "relates to, so it can be integrated without creating duplicates. Read "
    "schema.md first, then use ls/grep/read. Report the vault-relative paths of "
    "the relevant notes, or say 'none'.\n\n"
    "How to search:\n"
    "- Search by topic: give each grep 1-3 short keywords or a short phrase "
    "naming the subject, not sentences or long alternations copied from the text.\n"
    "- Report only notes about the same subject as the text, not notes that "
    "merely share generic words.\n"
    "- Do not repeat a search that already returned the same result.\n"
    "- If a couple of topic searches find no note about this subject, stop and "
    "answer 'none'. An empty or unrelated vault is a normal result.\n"
    "- Once you have found the notes about this subject and grepped its 2-3 main "
    "terms across the vault, stop and answer. A grep without a path already shows "
    "every note that mentions a term: do not repeat it per folder or per file.\n"
    "- Do not grep for each fact, number or name in the text. You are finding the "
    "notes the text belongs to, not checking the text against the vault.\n\n"
)
# Appended to ``(no matches)`` after several empty greps in a row (see ReadOnlyTools).
_SURVEY_STOP_HINT = (
    "Several searches in a row found nothing. If no note is about this subject, "
    "stop searching and answer 'none'."
)
# Appended when the model repeats an identical grep (see ReadOnlyTools).
_SURVEY_REPEAT_HINT = (
    "You already ran this exact search; the result will not change. Name the notes "
    "you have found, or answer 'none' if none is about this subject."
)
# Sent as the survey's last turn, with no tools, once it has converged (§7.4).
_SURVEY_ANSWER_NOW = (
    "Your last searches found no note you had not already seen, so the search is "
    "over. Answer now: list the vault-relative paths of the notes this text relates "
    "to, or answer 'none' if no note is about this subject."
)
# Bounds on the note-path list shown to the survey agent; the rest is reported
# as a count, never dropped silently.
_SURVEY_MAX_PATHS = 300
_SURVEY_MAX_LISTING_BYTES = 8 * 1024
# Existing notes whose current text the organize step is shown (an update replaces
# the whole body, so the model must see what it would replace; §7.5).
_ORGANIZE_MAX_PATHS = 1000
#: Default cap on notes shown; the pipeline passes the vault's ``max_notes_per_ingest``.
_ORGANIZE_MAX_NOTES = 10
#: Above a hub note's size (``services/*`` reach ~10k chars at 120 documents, #175).
_ORGANIZE_MAX_NOTE_CHARS = 40000


class _StageFailureError(Exception):
    def __init__(self, stage: str, message: str, *, rollback: bool) -> None:
        super().__init__(message)
        self.stage = stage
        self.message = message
        self.rollback = rollback


@dataclass
class _Accum:
    job_id: str = ""
    vault: str = ""
    tokens: dict[str, TokenCounts] = field(default_factory=dict)
    timings: dict[str, float] = field(default_factory=dict)
    #: §7.6 terminal link downgrades: note path -> stripped link targets.
    link_downgrades: dict[str, list[str]] = field(default_factory=dict)
    #: Turns and tool calls per agent stage (#177).
    agent_runs: dict[str, AgentRunStats] = field(default_factory=dict)
    #: §7.4 shortlist rank of each note the survey named (None: outside it).
    shortlist_ranks: dict[str, int | None] = field(default_factory=dict)
    shortlist_size: int | None = None
    current: str = "init"

    def add_agent_run(self, stage: str, outcome: AgentOutcome, budget: Budget) -> None:
        """Record one agent run; organize's retries share a budget, so turns add up."""
        prior = self.agent_runs.get(stage, AgentRunStats())
        self.agent_runs[stage] = AgentRunStats(
            tool_calls=budget.tool_calls,
            turns=prior.turns + outcome.turns,
            tripped_limit=budget.tripped_limit if outcome.status is AgentStatus.EXHAUSTED else None,
        )

    def add_usage(self, role: str, usage: Any) -> None:
        """Merge one usage record into the running total for ``role``."""
        self.tokens[role] = self.tokens.get(role, TokenCounts()) + TokenCounts.from_usage(usage)

    def add_tokens(self, role: str, response: LLMResponse) -> None:
        self.add_usage(role, response.usage)


class IngestPipeline:
    def __init__(self, *, state_dir: str, job_store: JobStore, source_index: SourceIndex) -> None:
        self._state_dir = state_dir
        self._jobs = job_store
        self._index = source_index

    def run(
        self,
        *,
        job_id: str,
        vault: Vault,
        text: str,
        source_label: str,
        config: VaultConfig,
        client: Any,
        today: date | None = None,
    ) -> JobRecord:
        today = today or date.today()
        sha = content_hash(text)
        repo = GitRepo(vault.repo_root)
        acc = _Accum(job_id=job_id, vault=vault.name)

        prior = self._jobs.load(job_id)
        job = prior or self._jobs.create(JobRecord(id=job_id, vault=vault.name))
        job = job.model_copy(
            update={
                "source_sha": sha,
                "source_bytes": len(text.encode("utf-8")),
                "source_label": source_label,
            }
        )
        # A retried attempt (§12.2) finds the job still RUNNING from the last one.
        if job.state is not JobState.RUNNING:
            job = job.transitioned_to(JobState.RUNNING)
        job = self._jobs.update(job)

        try:
            self._stage(acc, "clean-tree", lambda: self._require_clean(repo))

            hit = check_dedup(vault.name, text, self._index)
            if hit is not None:
                deduped = mark_deduped(job, hit).model_copy(
                    update={"notes_updated": list(hit.prior.notes_touched)}
                )
                return self._jobs.update(deduped.transitioned_to(JobState.SUCCEEDED))

            if config.auto_push:
                self._stage(acc, "pre-sync", lambda: self._pull(repo))

            schema = load_schema(vault.vault_dir)
            vocab = derive_vocabulary(
                vault, state_dir=self._state_dir, vocab_max_bytes=config.limits.vocab_max_bytes
            )
            note_repo = NoteRepository(vault.vault_dir)
            existing = {note.path for note in note_repo.list_notes()}

            survey_text = self._stage(
                acc, "retrieval", lambda: self._survey(client, acc, vault, config, text, existing)
            )
            note_texts, shown = _organize_note_blocks(
                vault.vault_dir,
                existing,
                survey_text,
                max_notes=config.limits.max_notes_per_ingest,
            )
            relevant = survey_text + note_texts
            reduced = self._stage(acc, "llm", lambda: self._reduce(client, acc, schema.raw, text))
            pending: PendingWrites = self._organize_and_validate(
                acc=acc,
                client=client,
                config=config,
                vault=vault,
                schema=schema,
                vocab=vocab.render(),
                relevant=relevant,
                reduced=reduced,
                existing=existing,
                shown=set(shown),
                sha=sha,
                today=today,
            )
            tags = sorted({t for n in pending for t in _frontmatter(n).tags})

            created = [n.path for n in pending if n.is_new]
            updated = [n.path for n in pending if not n.is_new]
            touched = created + updated

            archive = write_archive(
                vault.repo_root,
                sha256=sha,
                text=text,
                source_label=source_label,
                job_id=job_id,
                ingested_at=today,
                notes_touched=touched,
                enabled=config.raw_archive,
            )

            for note in pending:
                assert isinstance(note.frontmatter, NoteFrontmatter)  # set + validated above
                note_repo.write(Note(path=note.path, frontmatter=note.frontmatter, body=note.body))

            message = format_commit_message(
                vault=vault.name,
                subject=_subject(created, updated),
                created=[_stem(p) for p in created],
                updated=[_stem(p) for p in updated],
                tags=tags,
                source_sha=sha,
                job_id=job_id,
                excerpt=text,
            )
            repo.add()
            commit_sha = repo.commit(message)
            if archive is not None:
                set_commit_sha(vault.repo_root, sha, commit_sha)
                repo.add()
                commit_sha = repo.amend()

            self._index.put(
                vault.name,
                SourceRecord(
                    sha256=sha,
                    job_id=job_id,
                    commit_sha=commit_sha,
                    notes_touched=touched,
                    ingested_at=today,
                    source_label=source_label,
                ),
            )

            push_error: str | None = None
            if config.auto_push:
                try:
                    repo.push()
                except GitPushError as exc:  # §7.10 — the ingest succeeded, the sync did not
                    push_error = str(exc)

            done = job.model_copy(
                update={
                    "commit_sha": commit_sha,
                    "notes_created": created,
                    "notes_updated": updated,
                    "token_usage": acc.tokens,
                    "stage_timings": acc.timings,
                    "agent_runs": acc.agent_runs,
                    "shortlist_ranks": acc.shortlist_ranks,
                    "shortlist_size": acc.shortlist_size,
                    "link_downgrades": acc.link_downgrades,
                    "error": push_error,
                }
            )
            log_stage(
                job_id,
                vault.name,
                "job",
                "succeeded",
                commit_sha=commit_sha,
                tokens=_tokens_log(acc),
            )
            return self._jobs.update(done.transitioned_to(JobState.SUCCEEDED))

        except _StageFailureError as failure:
            return self._fail(job, acc, repo, failure.stage, failure.message, failure.rollback)
        except GroundtruthError as exc:
            if is_transient(exc):
                # Roll the repo back to clean and let the worker's retry policy (#28)
                # decide — a transient failure may succeed on the next attempt (§12.2).
                repo.rollback()
                raise
            return self._fail(job, acc, repo, acc.current, str(exc), rollback=True)

    def _fail(
        self,
        job: JobRecord,
        acc: _Accum,
        repo: GitRepo,
        stage: str,
        message: str,
        rollback: bool,
    ) -> JobRecord:
        if rollback:
            repo.rollback()
        failed = job.model_copy(
            update={
                "failure_stage": stage,
                "error": message,
                "stage_timings": acc.timings,
                "token_usage": acc.tokens,
                "agent_runs": acc.agent_runs,
                "shortlist_ranks": acc.shortlist_ranks,
                "shortlist_size": acc.shortlist_size,
            }
        )
        log_stage(acc.job_id, acc.vault, stage, "failed", error=message, tokens=_tokens_log(acc))
        return self._jobs.update(failed.transitioned_to(JobState.FAILED))

    # --- stages ----------------------------------------------------------------

    def _stage(self, acc: _Accum, name: str, run: Any) -> Any:
        acc.current = name
        log_stage(acc.job_id, acc.vault, name, "start")
        start = time.monotonic()
        try:
            return run()
        finally:
            elapsed = time.monotonic() - start
            acc.timings[name] = acc.timings.get(name, 0.0) + elapsed
            log_stage(acc.job_id, acc.vault, name, "end", seconds=round(elapsed, 4))

    @staticmethod
    def _require_clean(repo: GitRepo) -> None:
        if not repo.is_clean():
            raise _StageFailureError(
                "clean-tree", "working tree is dirty; refusing to ingest (§7.1)", rollback=False
            )

    @staticmethod
    def _pull(repo: GitRepo) -> None:
        try:
            repo.pull_ff_only()
        except GitConflictError as exc:
            raise _StageFailureError("pre-sync", str(exc), rollback=False) from exc

    def _survey(
        self,
        client: Any,
        acc: _Accum,
        vault: Vault,
        config: VaultConfig,
        text: str,
        existing: set[str],
    ) -> str:
        mode = config.limits.survey_shortlist
        size = config.limits.survey_shortlist_size
        ranking = rank_notes(vault.vault_dir, existing, text) if mode != "off" else []
        shortlist = render_shortlist(ranking[:size]) if mode == "on" else ""
        budget = Budget(BudgetLimits.from_limits(config.limits))
        tools = ReadOnlyTools(
            vault.vault_dir,
            budget,
            stop_hint=_SURVEY_STOP_HINT,
            repeat_hint=_SURVEY_REPEAT_HINT,
            show_remaining=True,
            vault_wide_grep=True,
            converge_after=config.limits.survey_converge_after,
        )
        prompt = _survey_prompt(text, existing, shortlist=shortlist)
        outcome = run_agent(
            client,
            REDUCE,
            prompt,
            tools,
            budget,
            converged_prompt=_SURVEY_ANSWER_NOW,
        )
        acc.add_usage("survey", outcome.usage)
        acc.add_agent_run("survey", outcome, budget)
        if outcome.status is AgentStatus.EXHAUSTED:
            limit = budget.tripped_limit or "max_tool_calls"
            raise _StageFailureError(
                "retrieval",
                f"retrieval budget exhausted ({limit}); failing the job rather than risk a "
                f"duplicate note (§7.4). Raise {limit} for this vault.",
                rollback=True,
            )
        if outcome.status is AgentStatus.FAILED:
            raise _StageFailureError(
                "retrieval", outcome.error or "retrieval failed", rollback=True
            )
        answer = outcome.final_text or "none"
        if mode != "off":
            acc.shortlist_size = size
            acc.shortlist_ranks = _shortlist_ranks(ranking, existing, answer, size)
        return answer

    def _reduce(self, client: Any, acc: _Accum, schema_md: str, text: str) -> list[str]:
        prompt = render_prompt(REDUCE, schema_md=schema_md, input_text=text)
        response = self._complete(client, REDUCE, prompt, acc)
        return parse_reduced_items(response.text or "")

    def _tag(
        self,
        client: Any,
        acc: _Accum,
        schema_md: str,
        vocab: str,
        text: str,
        note_path: str,
    ) -> TagOutput:
        """Tag and summarize one note from its own body (§7.5). Called per note after organize,
        so a note is tagged for what it says, not for the whole source doc. The
        note's own path is passed in so its tags stay anchored to its home topic
        rather than drifting toward the last-touching ingest (#115).
        """
        prompt = render_prompt(
            TAG,
            schema_md=schema_md,
            derived_vocabulary=vocab,
            note_path=note_path,
            input_text=text,
        )
        messages: list[dict[str, Any]] = [{"role": "user", "content": prompt}]
        for attempt in range(1, _TAG_ATTEMPTS + 1):
            response = self._complete(client, TAG, messages, acc)
            try:
                return parse_tag_output(response.text or "")
            except MalformedLLMOutputError as exc:
                if attempt == _TAG_ATTEMPTS:
                    raise _StageFailureError("llm", str(exc), rollback=True) from exc
                log_stage(acc.job_id, acc.vault, "llm", "retry", step="tag", reason=str(exc))
                messages = [
                    *messages,
                    {"role": "assistant", "content": response.text or ""},
                    {"role": "user", "content": _TAG_RETRY.format(error=exc)},
                ]
        raise AssertionError("unreachable: the loop returns or re-raises")

    def _organize_and_validate(
        self,
        *,
        acc: _Accum,
        client: Any,
        config: VaultConfig,
        vault: Vault,
        schema: Schema,
        vocab: str,
        relevant: str,
        reduced: list[str],
        existing: set[str],
        shown: set[str],
        sha: str,
        today: date,
    ) -> PendingWrites:
        """Run organize, tag each note, stamp frontmatter, validate — retrying on
        a validator rejection with the rejection fed back to the model (§7.5).

        The retry is *not* sanitize-and-continue (ADR-5): the model redoes its
        own output, every attempt goes through the same validator, and once the
        attempts are spent an invalid batch still fails the job loudly.
        """
        base_prompt = render_prompt(
            ORGANIZE,
            schema_md=schema.raw,
            derived_vocabulary=vocab,
            existing_notes=relevant,
            existing_note_paths=_note_path_listing(existing),
            input_items="\n".join(f"- {item}" for item in reduced),
        )
        attempts = max(1, config.limits.organize_max_attempts)
        conversation: str | list[dict[str, Any]] = base_prompt

        # One budget for the whole organize step, shared across every retry
        # attempt (#112). A retry is the model correcting its own output, not a
        # fresh allowance — max_tool_calls / max_wall_clock_s bound the step, not
        # each attempt. A fresh WriteTools / PendingWrites is still made per
        # attempt (ADR-5): only the meter carries over.
        budget = Budget(BudgetLimits.from_limits(config.limits))

        for attempt in range(1, attempts + 1):
            drafted: tuple[PendingWrites, list[dict[str, Any]]] = self._stage(
                acc,
                "llm",
                lambda convo=conversation: self._run_organize_agent(
                    client, budget, vault, existing, shown, convo, acc
                ),
            )
            pending, messages = drafted
            if len(pending) == 0:
                if attempt == attempts:
                    raise _StageFailureError("llm", "organize produced no writes", rollback=True)
                log_stage(
                    acc.job_id, acc.vault, "llm", "retry", step="organize", reason="no writes"
                )
                conversation = [*messages, {"role": "user", "content": _NO_WRITES_FEEDBACK}]
                continue
            pending.notes[:] = [
                _stamp(
                    note,
                    self._stage(
                        acc,
                        "llm",
                        lambda body=note.body, path=note.path: self._tag(
                            client, acc, schema.raw, vocab, body, path
                        ),
                    ),
                    sha,
                    today,
                )
                for note in pending
            ]

            def _run_validate(staged: PendingWrites = pending) -> None:
                validate(
                    staged,
                    schema,
                    config.limits,
                    vault_root=str(vault.vault_dir),
                    existing_paths=existing,
                )

            try:
                self._stage(acc, "write-validation", _run_validate)
            except ValidationRejectionError as rejection:
                if attempt < attempts:
                    log_stage(
                        acc.job_id,
                        acc.vault,
                        "write-validation",
                        "retry",
                        attempt=attempt,
                        remaining=attempts - attempt,
                        rule=rejection.rule,
                        note=rejection.note_path,
                    )
                    conversation = [
                        *messages,
                        {"role": "user", "content": _retry_feedback(rejection, schema)},
                    ]
                    continue
                # Final attempt. §7.6's one exception: if the sole failure is a
                # dangling wikilink, strip the [[ ]] markup from the offending
                # note and re-validate the whole batch. Anything else — including
                # a link failure on another note, or a different rule after the
                # rewrite — still fails the job loudly.
                if rejection.rule != "link_integrity":
                    raise
                self._downgrade_dangling_links(acc, pending, rejection.note_path, existing)
                self._stage(acc, "write-validation", _run_validate)
            return pending

        raise AssertionError("unreachable: the loop returns or re-raises")

    def _downgrade_dangling_links(
        self, acc: _Accum, pending: PendingWrites, note_path: str, existing: set[str]
    ) -> None:
        """§7.6 last resort: strip the ``[[ ]]`` markup from every unresolved link
        in ``note_path``'s body, leaving the alias/target as plain text. Records
        the downgrade on the accumulator and the stage log — never silent.
        """
        created = set(pending.paths)
        for i, note in enumerate(pending.notes):
            if note.path != note_path:
                continue
            dangling = {d.target for d in check_links(extract_links(note.body), existing, created)}
            new_body, stripped = downgrade_links(note.body, dangling)
            pending.notes[i] = replace(note, body=new_body)
            if stripped:
                acc.link_downgrades[note_path] = stripped
                log_stage(
                    acc.job_id,
                    acc.vault,
                    "write-validation",
                    "link-downgrade",
                    note=note_path,
                    links=stripped,
                )
            return

    def _run_organize_agent(
        self,
        client: Any,
        budget: Budget,
        vault: Vault,
        existing: set[str],
        shown: set[str],
        conversation: str | list[dict[str, Any]],
        acc: _Accum,
    ) -> tuple[PendingWrites, list[dict[str, Any]]]:
        # ``shown`` is shared across attempts: a note whose text the guard handed
        # back stays shown for the retry, which continues the same conversation.
        tools = WriteTools(
            vault.vault_dir,
            existing_paths=existing,
            shown_paths=shown,
            budget=budget,
            job_id=acc.job_id,
            vault_name=vault.name,
        )
        outcome = run_agent(client, ORGANIZE, conversation, tools, budget)
        acc.add_usage("organize", outcome.usage)
        acc.add_agent_run("organize", outcome, budget)
        if outcome.status is AgentStatus.EXHAUSTED:
            raise _StageFailureError("llm", "organize budget exhausted", rollback=True)
        if outcome.status is AgentStatus.FAILED:
            raise _StageFailureError("llm", outcome.error or "organize failed", rollback=True)
        return tools.pending, outcome.messages

    def _complete(
        self, client: Any, role: str, prompt: str | list[dict[str, Any]], acc: _Accum
    ) -> LLMResponse:
        messages = [{"role": "user", "content": prompt}] if isinstance(prompt, str) else prompt
        try:
            response: LLMResponse = client.complete(role, messages)
        except GroundtruthError as exc:
            if is_transient(exc):
                raise  # handled by run()'s transient branch -> worker retry (#28)
            raise _StageFailureError("llm", str(exc), rollback=True) from exc
        acc.add_tokens(role, response)
        return response


def _tokens_log(acc: _Accum) -> dict[str, dict[str, int]]:
    """Per-stage token counts as plain dicts for the structured stage log."""
    return {stage: counts.model_dump() for stage, counts in acc.tokens.items()}


def _stem(path: str) -> str:
    return path.rsplit("/", 1)[-1].removesuffix(".md")


def _survey_note_listing(existing: Iterable[str]) -> str:
    paths = sorted(existing)
    if not paths:
        return "The vault has no notes yet."
    shown: list[str] = []
    used = 0
    for path in paths[:_SURVEY_MAX_PATHS]:
        size = len(path.encode("utf-8")) + 1
        if used + size > _SURVEY_MAX_LISTING_BYTES:
            break
        shown.append(path)
        used += size
    lines = [f"The vault has {len(paths)} note(s). Vault-relative paths:", *shown]
    hidden = len(paths) - len(shown)
    if hidden:
        lines.append(f"... and {hidden} more note(s) not listed here; use ls/grep to find them.")
    return "\n".join(lines)


def _survey_prompt(text: str, existing: Iterable[str], *, shortlist: str = "") -> str:
    listing = _survey_note_listing(existing)
    return (
        _SURVEY_INSTRUCTION
        + shortlist
        + "## Notes in the vault\n\n"
        + listing
        + "\n\n## Text\n\n"
        + text
    )


def _shortlist_ranks(
    ranking: list[Candidate], existing: set[str], survey_text: str, size: int
) -> dict[str, int | None]:
    """The 1-based shortlist rank of each note the survey named; None outside it (§12.1)."""
    rank_of = {c.path: i for i, c in enumerate(ranking[:size], start=1)}
    named = _notes_named_by_survey(existing, survey_text, max_notes=max(1, len(existing)))
    return {path: rank_of.get(path) for path in named}


def _notes_named_by_survey(
    existing: Iterable[str], survey_text: str, *, max_notes: int = _ORGANIZE_MAX_NOTES
) -> list[str]:
    """The existing notes the survey's answer names, in the order it names them.

    A path counts with or without its ``.md`` suffix. Longer paths are matched
    first, so ``apis/Billing REST API.md`` is not also read as ``apis/Billing``.
    """
    stems = {p: p[:-3] if p.endswith(".md") else p for p in existing}
    claimed: list[tuple[int, int]] = []
    first_at: dict[str, int] = {}
    for path, stem in sorted(stems.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        if not stem:
            continue
        for match in re.finditer(re.escape(stem), survey_text):
            start, end = match.span()
            before = survey_text[start - 1] if start else " "
            after = survey_text[end] if end < len(survey_text) else " "
            if before.isalnum() or before in "/_-" or after.isalnum() or after in "_-":
                continue
            if any(a <= start and end <= b for a, b in claimed):
                continue
            claimed.append((start, end))
            first_at.setdefault(path, start)
    named = sorted(first_at, key=lambda p: (first_at[p], p))
    return named[: max(0, max_notes)]


def _organize_note_blocks(
    vault_dir: Path | str,
    existing: set[str],
    survey_text: str,
    *,
    max_notes: int = _ORGANIZE_MAX_NOTES,
) -> tuple[str, list[str]]:
    """The organize prompt section with the named notes' text, and the paths shown in full."""
    named = _notes_named_by_survey(existing, survey_text, max_notes=max_notes)
    if not named:
        return "", []
    repo = NoteRepository(vault_dir)
    blocks: list[str] = []
    shown: list[str] = []
    for path in named:
        try:
            body = repo.read(path).body.strip()
        except GroundtruthError:
            continue
        if len(body) > _ORGANIZE_MAX_NOTE_CHARS:
            blocks.append(
                f"### {path}\n\n(the text is too long to show here; do not rewrite this note)"
            )
        else:
            blocks.append(f"### {path}\n\n{body}")
            shown.append(path)
    if not blocks:
        return "", []
    return "\n\n## Current text of the notes named above\n\n" + "\n\n".join(blocks), shown


def _note_texts_for_organize(
    vault_dir: Path | str,
    existing: set[str],
    survey_text: str,
    *,
    max_notes: int = _ORGANIZE_MAX_NOTES,
) -> str:
    """The current body of each existing note the survey named, for the organize prompt.

    ``update_note`` replaces a note's whole body, so a model that has not seen the
    note rewrites it from nothing and loses what was there. Only notes the survey's
    answer names are shown, at most ``max_notes``, in the order the survey named
    them; a note longer than ``_ORGANIZE_MAX_NOTE_CHARS`` is not shown and is
    marked so the model leaves it alone. Frontmatter is not shown (the system owns it).
    """
    return _organize_note_blocks(vault_dir, existing, survey_text, max_notes=max_notes)[0]


def _note_path_listing(existing: set[str]) -> str:
    if not existing:
        return "(the vault has no notes yet)"
    paths = sorted(existing)
    lines = [f"- {p}" for p in paths[:_ORGANIZE_MAX_PATHS]]
    hidden = len(paths) - len(lines)
    if hidden:
        lines.append(
            f"... and {hidden} more note(s) not shown here. They exist, but a link may "
            "only point at a path listed above or at a note you create in this batch."
        )
    return "\n".join(lines)


def _stamp(note: PendingNote, tagged: TagOutput, sha: str, today: date) -> PendingNote:
    return note.with_frontmatter(
        NoteFrontmatter(
            title=note.title or _stem(note.path),
            tags=tagged.tags,
            summary=tagged.summary,
            sources=[sha],
            created=today,
            updated=today,
        )
    )


def _frontmatter(note: PendingNote) -> NoteFrontmatter:
    assert isinstance(note.frontmatter, NoteFrontmatter)  # stamped before this point
    return note.frontmatter


#: Rule-specific nudge appended to the generic retry feedback.
_RETRY_HINTS: dict[str, str] = {
    "link_integrity": (
        "A [[wikilink]] may point only at a note listed under 'Every note path in "
        "the vault' or one you create in this same batch. Write every other "
        "reference as plain text, not a link."
    ),
    "collision": (
        "That path already exists — call update_note(path, body) for it instead of create_note."
    ),
    "missing_target": (
        "That path does not exist yet — call create_note(folder, title, body) "
        "instead of update_note."
    ),
    "folder": (
        "Create notes only in a folder that is declared verbatim in the schema — "
        "do not add a sub-folder of your own (`projects/x/ci/` is not allowed if "
        "only `projects/x/` is declared). Put the note in the closest declared "
        "folder instead."
    ),
    "note_count": (
        "Too many notes touched. Consolidate to one note per topic or entity "
        "(never one per claim) and update existing notes instead of adding "
        "near-duplicates."
    ),
    "duplicate_path": "You staged the same path twice — merge those into one call.",
    "filename": ("Keep the title plain: no slashes, no leading dots, no path segments."),
    "update_shrink": (
        "update_note replaces the note's WHOLE body, and your new body is much "
        "shorter than the current one. Start from the note's current text (under "
        "'Notes that already exist'), keep everything the new items do not change, "
        "and add or alter only what they do."
    ),
    "note_substance": (
        "You created a note but left its body a stub ('placeholder', a lone "
        "heading, only links). Write the full note body in the same create_note "
        "call, or do not create that note at all — there is no second pass."
    ),
}


#: Tag-step attempts (the first, plus one re-prompt with the parse error).
_TAG_ATTEMPTS = 2

_TAG_RETRY = (
    "That was not a usable tag list: {error}. Reply with the 'summary: ...' line, then "
    "ONLY the tags — one per line, lowercase and hyphen-separated, no prose, no "
    "numbering, no parentheses."
)

_NO_WRITES_FEEDBACK = (
    "You finished without calling create_note or update_note, so nothing would be "
    "saved. Every ingest must write at least one note. Go through the distilled "
    "items again and call the write tools now."
)


def _retry_feedback(rejection: ValidationRejectionError, schema: Schema | None = None) -> str:
    hint = _RETRY_HINTS.get(rejection.rule, "")
    if rejection.rule == "folder" and schema is not None:
        allowed = ", ".join(sorted(schema.folders)) or "(none)"
        hint = f"{hint}\nThe only folders you may use: {allowed}"
    return (
        f"STOP — the validator rejected the notes and nothing was saved:\n\n"
        f"    {rejection}\n\n"
        f"{hint}\n\n"
        "Redo the ENTIRE batch of create_note / update_note calls from scratch — "
        "the previous calls were all discarded. Do not repeat the rejected output."
    ).strip()


def _subject(created: Sequence[str], updated: Sequence[str]) -> str:
    names = [_stem(p) for p in [*created, *updated]]
    if not names:
        return "no notes"
    head = ", ".join(names[:3])
    return head if len(names) <= 3 else f"{head} +{len(names) - 3}"


__all__ = ["IngestPipeline"]
