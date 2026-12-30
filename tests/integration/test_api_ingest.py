from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from groundtruth.api.app import create_app
from groundtruth.api.ingest import build_ingest_router
from groundtruth.api.services import Services
from groundtruth.auth import build_strategy
from groundtruth.ingest.dedup import content_hash
from groundtruth.llm.client import LLMResponse, TokenUsage, ToolCall
from groundtruth.models import SourceRecord
from groundtruth.storage.job_store import JobStore
from groundtruth.storage.registry import VaultRegistry
from groundtruth.storage.source_index import SourceIndex

pytestmark = pytest.mark.integration

TEXT = "Acme Corp was founded in 1996. It is a vendor.\n"


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


class ScriptedClient:
    def __init__(self, responses: list) -> None:
        self._responses = list(responses)

    def complete(self, role, messages, **kw):  # type: ignore[no-untyped-def]
        return self._responses.pop(0)


def _happy() -> list[LLMResponse]:
    return [
        LLMResponse(role="a", model="m", text="none"),  # survey
        LLMResponse(role="a", model="m", text="- Acme founded 1996."),  # reduce
        LLMResponse(
            role="organize",
            model="m",
            text=None,
            tool_calls=[
                ToolCall(
                    id="c",
                    name="create_note",
                    arguments={"folder": "companies", "title": "Acme", "body": "Founded 1996."},
                )
            ],
            usage=TokenUsage(1, 1, 2),
        ),
        LLMResponse(role="organize", model="m", text="done"),
        LLMResponse(role="a", model="m", text="company\nvendor"),  # tag — per note
    ]


@pytest.fixture
def env(tmp_path: Path) -> tuple[TestClient, Services, Path]:
    repo = tmp_path / "repo"
    (repo / "work").mkdir(parents=True)
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "t@t")
    _git(repo, "config", "user.name", "t")
    (repo / "work" / "schema.md").write_text("# Schema\n\n## Folders\n- companies/\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-m", "seed")

    state = tmp_path / "state"
    registry = VaultRegistry(state)
    registry.register("work", repo)
    services = Services(
        state_dir=str(state),
        registry=registry,
        job_store=JobStore(state),
        source_index=SourceIndex(state),
        client_override=ScriptedClient(_happy()),
    )
    client = TestClient(
        create_app(auth=build_strategy("none"), routers=[build_ingest_router(services)])
    )
    return client, services, repo


class TestIngest:
    def test_returns_job_id_immediately(self, env: tuple[TestClient, Services, Path]) -> None:
        client, _, _ = env
        body = client.post("/ingest", json={"vault": "work", "text": TEXT}).json()
        assert body["id"] and body["state"] == "queued"

    def test_wait_true_returns_completed_result(
        self, env: tuple[TestClient, Services, Path]
    ) -> None:
        client, _, _ = env
        body = client.post("/ingest?wait=true", json={"vault": "work", "text": TEXT}).json()
        assert body["state"] == "succeeded"
        assert body["notes_created"] == ["companies/Acme.md"]
        assert body["commit_sha"]
        # token_usage is now dict[str, {prompt,completion,total}] keyed by stage
        assert set(body["token_usage"]) == {"survey", "reduce", "organize", "tag"}
        assert body["token_usage"]["organize"] == {
            "prompt_tokens": 1,
            "completion_tokens": 1,
            "total_tokens": 2,
        }

    def test_wait_true_on_failure_returns_the_failure(self, tmp_path: Path) -> None:
        repo = tmp_path / "repo"
        (repo / "work").mkdir(parents=True)
        _git(repo, "init", "-b", "main")
        _git(repo, "config", "user.email", "t@t")
        _git(repo, "config", "user.name", "t")
        (repo / "work" / "schema.md").write_text("# Schema\n\n## Folders\n- companies/\n")
        _git(repo, "add", "-A")
        _git(repo, "commit", "-m", "seed")
        (repo / "work" / "dirty.md").write_text("unsaved\n")  # dirty tree

        state = tmp_path / "state"
        reg = VaultRegistry(state)
        reg.register("work", repo)
        services = Services(
            state_dir=str(state),
            registry=reg,
            job_store=JobStore(state),
            source_index=SourceIndex(state),
            client_override=ScriptedClient([]),
        )
        client = TestClient(
            create_app(auth=build_strategy("none"), routers=[build_ingest_router(services)])
        )
        body = client.post("/ingest?wait=true", json={"vault": "work", "text": TEXT}).json()
        assert body["state"] == "failed"
        assert body["failure_stage"] == "clean-tree"

    def test_dedup_hit_is_flagged(self, env: tuple[TestClient, Services, Path]) -> None:
        client, services, _ = env
        services.source_index.put(
            "work",
            SourceRecord(
                sha256=content_hash(TEXT),
                job_id="01PRIOR",
                commit_sha="c0ffee",
                notes_touched=["companies/Acme.md"],
                ingested_at=__import__("datetime").date(2026, 1, 1),
            ),
        )
        body = client.post("/ingest?wait=true", json={"vault": "work", "text": TEXT}).json()
        assert body["state"] == "succeeded"
        assert body["deduplicated"] is True

    def test_unregistered_vault_is_422(self, env: tuple[TestClient, Services, Path]) -> None:
        client, _, _ = env
        resp = client.post("/ingest", json={"vault": "ghost", "text": TEXT})
        assert resp.status_code == 422

    def test_empty_text_is_422(self, env: tuple[TestClient, Services, Path]) -> None:
        client, _, _ = env
        assert client.post("/ingest", json={"vault": "work", "text": ""}).status_code == 422


class TestJobs:
    def test_get_job_returns_the_record(self, env: tuple[TestClient, Services, Path]) -> None:
        client, _, _ = env
        job_id = client.post("/ingest?wait=true", json={"vault": "work", "text": TEXT}).json()["id"]
        got = client.get(f"/jobs/{job_id}").json()
        assert got["id"] == job_id
        assert got["state"] == "succeeded"
        assert got["source_bytes"] == len(TEXT.encode())
        assert "started_at" in got and "stage_timings" in got and "token_usage" in got

    def test_the_source_label_round_trips_to_the_job_record(
        self, env: tuple[TestClient, Services, Path]
    ) -> None:
        # #177: a failed job must be traceable to its document
        client, _, _ = env
        job_id = client.post(
            "/ingest", json={"vault": "work", "text": TEXT, "source_label": "wave1/a.md"}
        ).json()["id"]
        assert client.get(f"/jobs/{job_id}").json()["source_label"] == "wave1/a.md"
        assert client.get("/jobs").json()[0]["source_label"] == "wave1/a.md"

    def test_the_job_response_carries_agent_runs(
        self, env: tuple[TestClient, Services, Path]
    ) -> None:
        client, _, _ = env
        body = client.post("/ingest?wait=true", json={"vault": "work", "text": TEXT}).json()
        assert set(body["agent_runs"]) == {"survey", "organize"}
        assert set(body["agent_runs"]["survey"]) == {"tool_calls", "turns", "tripped_limit"}

    def test_unknown_job_is_404(self, env: tuple[TestClient, Services, Path]) -> None:
        client, _, _ = env
        assert client.get("/jobs/nope").status_code == 404

    def test_list_jobs_returns_recent_first(self, env: tuple[TestClient, Services, Path]) -> None:
        client, _, _ = env
        client.post("/ingest?wait=true", json={"vault": "work", "text": TEXT})
        client.post("/ingest?wait=true", json={"vault": "work", "text": TEXT + " more"})
        jobs = client.get("/jobs").json()
        assert len(jobs) == 2
        assert jobs[0]["updated_at"] >= jobs[1]["updated_at"]
        assert client.get("/jobs?limit=1").json() == [jobs[0]]

    def test_job_records_cannot_hold_a_secret(self, env: tuple[TestClient, Services, Path]) -> None:
        # The job store refuses a secret-shaped record outright (invariant 6);
        # the response layer also redacts defensively.
        from groundtruth.models import JobRecord, JobState
        from groundtruth.storage.job_store import JobStoreError

        _, services, _ = env
        services.job_store.create(JobRecord(id="leaky", vault="work"))
        running = services.job_store.update(
            services.job_store.load("leaky").transitioned_to(JobState.RUNNING)
        )
        with pytest.raises(JobStoreError):
            services.job_store.update(
                running.model_copy(
                    update={"error": "boom sk-ABCDEF0123456789ABCDEF"}
                ).transitioned_to(JobState.FAILED)
            )


def test_the_job_response_shows_a_wait_for_the_llm(
    env: tuple[TestClient, Services, Path],
) -> None:
    # §12.2 (#174): GET /jobs/{id} says the job is waiting for the LLM, since when, and why
    from datetime import UTC, datetime

    from groundtruth.models import JobRecord, JobState

    client, services, _ = env
    since = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)
    services.job_store.create(JobRecord(id="w", vault="work"))
    services.job_store.update(
        services.job_store.load("w")
        .transitioned_to(JobState.RUNNING)
        .model_copy(
            update={
                "attempts": 4,
                "llm_unavailable_since": since,
                "llm_unavailable_error": "could not reach http://llm/v1/chat/completions",
            }
        )
    )
    got = client.get("/jobs/w").json()
    assert got["state"] == "running"
    assert got["attempts"] == 4
    assert got["llm_unavailable_since"].startswith("2026-12-30T12:00")
    assert "could not reach" in got["llm_unavailable_error"]


def test_services_wait_for_the_llm_by_default(tmp_path: Path) -> None:
    services = Services(
        state_dir=str(tmp_path / "state"),
        registry=VaultRegistry(tmp_path / "state"),
        job_store=JobStore(tmp_path / "state"),
        source_index=SourceIndex(tmp_path / "state"),
    )
    assert services.llm_unavailable_timeout_s == 86400.0
