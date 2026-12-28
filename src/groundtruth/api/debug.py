"""Debug endpoints for the LLM call logs (spec §10.1, §12.4).

Adapter only. Read-only; when ``llm_logging`` is off both endpoints answer 404
and touch nothing on disk. Ids are validated in the core before any path is built.
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Query
from fastapi.responses import FileResponse

from .services import Services


def build_debug_router(services: Services) -> APIRouter:
    router = APIRouter()

    @router.get("/debug/llm-logs")
    def list_llm_logs(limit: int = Query(50, ge=1, le=500)) -> list[dict[str, Any]]:
        return [asdict(info) for info in services.list_llm_logs(limit)]

    @router.get("/debug/llm-logs/{log_id}")
    def read_llm_log(log_id: str) -> FileResponse:
        path = services.llm_log_path(log_id)
        return FileResponse(path, media_type="application/x-ndjson", filename=f"{log_id}.jsonl")

    return router


__all__ = ["build_debug_router"]
