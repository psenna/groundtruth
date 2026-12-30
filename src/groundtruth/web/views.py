"""Web UI: query, ingest and job-queue views (spec §10.3). htmx over FastAPI,
no build step.

Adapter only — every handler is a form/param parse plus one or two
:class:`Services` calls plus a template render. A refusal renders **as a
refusal**, visually distinct from an error and from an empty result. The
``_ago`` / ``_waited`` / ``_ran`` / ``_job_row`` helpers are presentation
formatting, not business logic.
"""

from __future__ import annotations

import html
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from ..api.ingest import JobResponse
from ..api.services import Services
from ..models import JobRecord, JobState, Refusal
from ..recovery.format import render_answer, render_refusal
from ..redaction import redact

_TEMPLATES = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))
_WIKILINK = re.compile(r"\[\[([^\[\]|]+?)\]\]")


def _ago(when: datetime | None, now: datetime) -> str:
    if when is None:
        return "—"
    secs = max(0, int((now - when).total_seconds()))
    for size, unit in ((86400, "d"), (3600, "h"), (60, "m")):
        if secs >= size:
            return f"{secs // size}{unit} ago"
    return f"{secs}s ago" if secs else "just now"


def _clock(seconds: float) -> str:
    if seconds < 0:
        seconds = 0
    return f"{seconds:.1f}s" if seconds < 60 else f"{seconds / 60:.1f}m"


def _bytes(n: int | None) -> str:
    if n is None:
        return "—"
    if n < 1024:
        return f"{n} B"
    if n < 1024 * 1024:
        return f"{n / 1024:.1f} KB"
    return f"{n / (1024 * 1024):.1f} MB"


def _waited(rec: JobRecord, now: datetime) -> str:
    """Time the job sat in the queue: created -> started (or -> now if still queued)."""
    if rec.created_at is None:
        return "—"
    end = rec.started_at or (now if rec.state is JobState.QUEUED else rec.created_at)
    return _clock((end - rec.created_at).total_seconds())


def _ran(rec: JobRecord, now: datetime) -> str:
    """Wall-clock time actually running: started -> finished (or -> now if running)."""
    if rec.started_at is None:
        return "—"
    end = now if rec.state is JobState.RUNNING else (rec.updated_at or now)
    return _clock((end - rec.started_at).total_seconds())


def _job_row(rec: JobRecord, now: datetime) -> dict[str, Any]:
    return {
        "id": rec.id,
        "vault": rec.vault,
        "state": rec.state.value,
        "created": _ago(rec.created_at, now),
        "waited": _waited(rec, now),
        "ran": _ran(rec, now),
        "text_size": _bytes(rec.source_bytes),
        "notes": len(rec.notes_created) + len(rec.notes_updated),
        "created_n": len(rec.notes_created),
        "updated_n": len(rec.notes_updated),
        "deduplicated": rec.dedup_of is not None,
        "failure_stage": rec.failure_stage,
        "error": rec.error,
        "attempts": rec.attempts,
        "waiting_for_llm": rec.state is JobState.RUNNING and rec.llm_unavailable_since is not None,
    }


def _iso(when: datetime | None) -> str | None:
    return when.isoformat(timespec="seconds") if when else None


def _job_detail(rec: JobRecord, now: datetime) -> dict[str, Any]:
    """Everything on a job record, shaped for the overlay."""
    row = _job_row(rec, now)
    row["error"] = redact(rec.error) if rec.error else None
    row.update(
        {
            "source_sha": rec.source_sha,
            "commit_sha": rec.commit_sha,
            "dedup_of": rec.dedup_of,
            "notes_created": list(rec.notes_created),
            "notes_updated": list(rec.notes_updated),
            "stage_timings": [
                {"stage": s, "seconds": f"{v:.1f}"} for s, v in rec.stage_timings.items()
            ],
            "token_usage": [
                {
                    "role": r,
                    "prompt_tokens": u.prompt_tokens,
                    "completion_tokens": u.completion_tokens,
                    "total_tokens": u.total_tokens,
                }
                for r, u in rec.token_usage.items()
            ],
            "tokens_total": sum(u.total_tokens for u in rec.token_usage.values()),
            "attempt_errors": [redact(e) for e in rec.attempt_errors],
            "llm_unavailable_since": _iso(rec.llm_unavailable_since),
            "llm_unavailable_error": (
                redact(rec.llm_unavailable_error) if rec.llm_unavailable_error else None
            ),
            "created_at": _iso(rec.created_at),
            "started_at": _iso(rec.started_at),
            "updated_at": _iso(rec.updated_at),
        }
    )
    return row


def _queue_context(services: Services, limit: int) -> dict[str, Any]:
    now = datetime.now(UTC)
    recs = services.list_recent_jobs(limit)
    rows = [_job_row(r, now) for r in recs]
    counts = {s.value: sum(1 for r in recs if r.state is s) for s in JobState}
    return {"rows": rows, "counts": counts, "total": len(recs)}


def _render_answer_html(vault: str, text: str) -> str:
    """Escape the answer prose and turn ``[[path]]`` into Browse links."""
    parts: list[str] = []
    last = 0
    for match in _WIKILINK.finditer(text):
        parts.append(html.escape(text[last : match.start()]))
        path = match.group(1).strip()
        parts.append(
            f'<a href="/browse/{html.escape(vault)}/{html.escape(path)}">'
            f"[[{html.escape(path)}]]</a>"
        )
        last = match.end()
    parts.append(html.escape(text[last:]))
    return "".join(parts).replace("\n", "<br>")


def build_web_router(services: Services) -> APIRouter:
    # The htmx form/poll endpoints live under /ui/ so they never collide with the
    # JSON API's POST /query, POST /ingest and GET /jobs/{id} — both routers are
    # mounted on the same app, and a form body posted to the JSON route 422s.
    router = APIRouter(include_in_schema=False)

    def _vaults() -> list[str]:
        return [v.name for v in services.list_vaults()]

    @router.get("/", response_class=HTMLResponse)
    def query_view(request: Request) -> Any:
        return _TEMPLATES.TemplateResponse(
            request, "query.html", {"vaults": _vaults(), "nav": "query"}
        )

    @router.get("/ingest", response_class=HTMLResponse)
    def ingest_view(request: Request) -> Any:
        return _TEMPLATES.TemplateResponse(
            request, "ingest.html", {"vaults": _vaults(), "nav": "ingest"}
        )

    @router.post("/ui/ingest", response_class=HTMLResponse)
    def submit_ingest(request: Request, vault: str = Form(...), text: str = Form(...)) -> Any:
        result = services.submit_ingest(vault, text, "web", wait=False, timeout=0.0)
        job_id = result if isinstance(result, str) else result.id
        job = JobResponse.of(services.get_job(job_id)).model_dump()
        return _TEMPLATES.TemplateResponse(request, "_job.html", {"job": job})

    @router.get("/ui/jobs/{job_id}", response_class=HTMLResponse)
    def job_status(request: Request, job_id: str) -> Any:
        job = JobResponse.of(services.get_job(job_id)).model_dump()
        return _TEMPLATES.TemplateResponse(request, "_job.html", {"job": job})

    @router.get("/ui/jobs/{job_id}/detail", response_class=HTMLResponse)
    def job_detail(request: Request, job_id: str) -> Any:
        job = _job_detail(services.get_job(job_id), datetime.now(UTC))
        return _TEMPLATES.TemplateResponse(request, "_job_detail.html", {"job": job})

    @router.get("/queue", response_class=HTMLResponse)
    def queue_view(request: Request, limit: int = 100) -> Any:
        ctx: dict[str, Any] = {"nav": "queue"}
        ctx.update(_queue_context(services, limit))
        return _TEMPLATES.TemplateResponse(request, "queue.html", ctx)

    @router.get("/ui/queue", response_class=HTMLResponse)
    def queue_fragment(request: Request, limit: int = 100) -> Any:
        return _TEMPLATES.TemplateResponse(
            request, "_queue_table.html", _queue_context(services, limit)
        )

    @router.post("/ui/query", response_class=HTMLResponse)
    def submit_query(request: Request, vault: str = Form(...), question: str = Form(...)) -> Any:
        result = services.query(vault, question)
        context: dict[str, Any]
        if isinstance(result, Refusal):
            context = {
                "outcome": "refused",
                "reason": result.reason,
                "message": render_refusal(result),
            }
        else:
            context = {
                "outcome": "answer",
                "rendered_answer": _render_answer_html(vault, render_answer(result)),
                "citations": [{"vault": c.vault, "path": c.path} for c in result.citations],
            }
        return _TEMPLATES.TemplateResponse(request, "_answer.html", context)

    return router


__all__ = ["build_web_router"]
