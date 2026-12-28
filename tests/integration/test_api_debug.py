from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from groundtruth.api.app import create_app
from groundtruth.api.debug import build_debug_router
from groundtruth.api.query import build_query_router
from groundtruth.api.services import Services
from groundtruth.auth import build_strategy
from groundtruth.llm.client import LLMResponse
from groundtruth.storage.job_store import JobStore
from groundtruth.storage.registry import VaultRegistry
from groundtruth.storage.source_index import SourceIndex

pytestmark = pytest.mark.integration

JOB = "a" * 32


class _Client:
    def complete(self, role, messages, **kw):  # type: ignore[no-untyped-def]
        return LLMResponse(role=role, model="m", text="The vault does not contain this.")


def _make(tmp_path: Path, *, llm_logging: bool, auth: str = "none") -> TestClient:
    vdir = tmp_path / "repo" / "work"
    vdir.mkdir(parents=True)
    (vdir / "schema.md").write_text("# Schema\n\n## Folders\n- x/\n")
    state = tmp_path / "state"
    registry = VaultRegistry(state)
    registry.register("work", tmp_path / "repo")
    services = Services(
        state_dir=str(state),
        registry=registry,
        job_store=JobStore(state),
        source_index=SourceIndex(state),
        client_override=_Client(),
        llm_logging=llm_logging,
        environ={"GT_TOKEN": "s3cret-token"},
    )
    strategy = build_strategy(auth, {"bearer_token_env": "GT_TOKEN"}, environ=services.environ)
    app = create_app(
        auth=strategy, routers=[build_query_router(services), build_debug_router(services)]
    )
    return TestClient(app)


def _seed(tmp_path: Path, log_id: str, ts: int) -> Path:
    path = tmp_path / "state" / "llm" / f"{log_id}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"role": "tag", "vault": "work", "prompt": []}) + "\n")
    os.utime(path, (ts, ts))
    return path


class TestQueryLogId:
    def test_response_carries_llm_log_id_when_logging_is_on(self, tmp_path: Path) -> None:
        client = _make(tmp_path, llm_logging=True)
        body = client.post("/query", json={"vault": "work", "question": "q?"}).json()
        assert body["llm_log_id"].startswith("query-")
        assert (tmp_path / "state" / "llm" / f"{body['llm_log_id']}.jsonl").is_file()

    def test_response_has_no_llm_log_id_when_logging_is_off(self, tmp_path: Path) -> None:
        client = _make(tmp_path, llm_logging=False)
        body = client.post("/query", json={"vault": "work", "question": "q?"}).json()
        assert "llm_log_id" not in body


class TestDebugEndpoints:
    def test_list_is_404_when_logging_is_off(self, tmp_path: Path) -> None:
        client = _make(tmp_path, llm_logging=False)
        resp = client.get("/debug/llm-logs")
        assert resp.status_code == 404
        assert "llm_logging" in resp.json()["detail"]

    def test_download_is_404_when_logging_is_off_even_if_the_file_exists(
        self, tmp_path: Path
    ) -> None:
        client = _make(tmp_path, llm_logging=False)
        _seed(tmp_path, JOB, 1)
        assert client.get(f"/debug/llm-logs/{JOB}").status_code == 404

    def test_list_returns_newest_first(self, tmp_path: Path) -> None:
        client = _make(tmp_path, llm_logging=True)
        _seed(tmp_path, JOB, 1_700_000_000)
        _seed(tmp_path, "query-" + "b" * 32, 1_700_000_500)
        items = client.get("/debug/llm-logs").json()
        assert [i["id"] for i in items] == ["query-" + "b" * 32, JOB]
        assert set(items[0]) == {"id", "kind", "vault", "modified", "size_bytes"}
        assert items[0]["kind"] == "query"

    def test_list_limit_is_validated(self, tmp_path: Path) -> None:
        client = _make(tmp_path, llm_logging=True)
        assert client.get("/debug/llm-logs?limit=0").status_code == 422
        assert client.get("/debug/llm-logs?limit=1").status_code == 200

    def test_download_returns_the_raw_ndjson_file(self, tmp_path: Path) -> None:
        client = _make(tmp_path, llm_logging=True)
        path = _seed(tmp_path, JOB, 1)
        resp = client.get(f"/debug/llm-logs/{JOB}")
        assert resp.status_code == 200
        assert resp.headers["content-type"].startswith("application/x-ndjson")
        assert f"{JOB}.jsonl" in resp.headers["content-disposition"]
        assert resp.content == path.read_bytes()

    def test_unknown_id_is_404(self, tmp_path: Path) -> None:
        client = _make(tmp_path, llm_logging=True)
        assert client.get(f"/debug/llm-logs/{'d' * 32}").status_code == 404

    @pytest.mark.parametrize("bad", ["short", "A" * 32, JOB + ".jsonl"])
    def test_malformed_id_is_400(self, tmp_path: Path, bad: str) -> None:
        client = _make(tmp_path, llm_logging=True)
        assert client.get(f"/debug/llm-logs/{bad}").status_code == 400

    def test_a_path_traversal_attempt_never_returns_a_file(self, tmp_path: Path) -> None:
        client = _make(tmp_path, llm_logging=True)
        (tmp_path / "state" / "secret.txt.jsonl").write_text("do not leak")
        resp = client.get("/debug/llm-logs/..%2Fsecret.txt")
        assert resp.status_code in (400, 404)
        assert "do not leak" not in resp.text

    def test_requires_authentication(self, tmp_path: Path) -> None:
        client = _make(tmp_path, llm_logging=True, auth="bearer")
        _seed(tmp_path, JOB, 1)
        assert client.get("/debug/llm-logs").status_code == 401
        assert client.get(f"/debug/llm-logs/{JOB}").status_code == 401
        headers = {"Authorization": "Bearer s3cret-token"}
        assert client.get("/debug/llm-logs", headers=headers).status_code == 200
