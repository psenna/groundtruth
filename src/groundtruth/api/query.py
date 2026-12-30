"""Query, notes and schema read endpoints (spec §10.1, §8, §9.1).

Adapter only. Query delegates to recovery (#24) + the unbypassable grounding
check (#25). There is **no write path** in this module (invariant 1).
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from ..recovery.format import to_payload
from .app import outcome_response
from .services import Services


class QueryRequest(BaseModel):
    vault: str
    question: str = Field(min_length=1)


def build_query_router(services: Services) -> APIRouter:
    router = APIRouter()

    @router.post("/query")
    def query(request: QueryRequest) -> Any:
        # Both an answer and a refusal are HTTP 200 (§8.4).
        result, log_id = services.query_with_log(request.vault, request.question)
        if log_id is None:
            return outcome_response(result)
        # §10.1: with llm_logging on, name the log file so it can be fetched (§12.4).
        payload = to_payload(result)
        payload["llm_log_id"] = log_id
        return JSONResponse(status_code=200, content=payload)

    @router.get("/notes")
    def list_notes(
        vault: str, tag: str | None = None, path: str | None = None
    ) -> list[dict[str, Any]]:
        return [
            {
                "path": n.path,
                "title": n.frontmatter.title,
                "tags": n.frontmatter.tags,
                "summary": n.frontmatter.summary,
            }
            for n in services.list_notes(vault, tag=tag, path_prefix=path)
        ]

    @router.get("/notes/{vault}/{path:path}")
    def read_note(vault: str, path: str) -> dict[str, Any]:
        note = services.read_note(vault, path)
        return {
            "path": note.path,
            "frontmatter": {
                "title": note.frontmatter.title,
                "tags": note.frontmatter.tags,
                "summary": note.frontmatter.summary,
                "sources": note.frontmatter.sources,
                "created": note.frontmatter.created.isoformat(),
                "updated": note.frontmatter.updated.isoformat(),
            },
            "body": note.body,
        }

    @router.get("/schema/{vault}")
    def read_schema(vault: str) -> dict[str, str]:
        return {"schema_md": services.read_schema(vault)}

    return router


__all__ = ["build_query_router"]
