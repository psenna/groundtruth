"""Services wires config values into the pieces it constructs per request."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import ClassVar

import pytest

from groundtruth.api import services as services_mod
from groundtruth.api.services import Services
from groundtruth.llm.client import LLMResponse, ToolCall
from groundtruth.storage.job_store import JobStore
from groundtruth.storage.registry import VaultRegistry
from groundtruth.storage.source_index import SourceIndex


class _CaptureClient:
    """Records the kwargs it was built with; answers with an immediate no-op."""

    last_kwargs: ClassVar[dict[str, object]] = {}

    def __init__(self, models: object, **kwargs: object) -> None:
        _CaptureClient.last_kwargs = kwargs

    def complete(self, role: str, messages: object, **kw: object) -> LLMResponse:
        return LLMResponse(role=role, model="m", text="I don't know.", tool_calls=[])


@pytest.fixture
def vault_repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "work").mkdir(parents=True)
    (root / "work" / "schema.md").write_text("# Schema\n\n## Folders\n- x/\n")
    return root


def _services(tmp_path: Path, vault_repo: Path, **kw: object) -> Services:
    state = tmp_path / "state"
    registry = VaultRegistry(state)
    registry.register("work", vault_repo)
    return Services(
        state_dir=str(state),
        registry=registry,
        job_store=JobStore(state),
        source_index=SourceIndex(state),
        environ={},
        **kw,
    )


def test_llm_timeout_defaults_to_60s(tmp_path: Path, vault_repo: Path) -> None:
    assert _services(tmp_path, vault_repo).llm_timeout_s == 60.0


def test_query_builds_the_llm_client_with_the_configured_timeout(
    tmp_path: Path, vault_repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(services_mod, "LLMClient", _CaptureClient)
    svc = _services(tmp_path, vault_repo, llm_timeout_s=300.0)

    svc.query("work", "anything?")  # returns a refusal; we only care about construction

    assert _CaptureClient.last_kwargs["timeout"] == 300.0


class _ScriptedClient:
    """One ``ls`` tool call, then a final text answer."""

    def __init__(self) -> None:
        self._responses = [
            LLMResponse(
                role="answer",
                model="m",
                text=None,
                tool_calls=[ToolCall(id="c0", name="ls", arguments={"path": "."})],
            ),
            LLMResponse(role="answer", model="m", text="I don't know.", tool_calls=[]),
        ]

    def complete(self, role: str, messages: object, **kw: object) -> LLMResponse:
        return self._responses.pop(0)


def _query_logs(tmp_path: Path) -> list[Path]:
    return sorted((tmp_path / "state" / "llm").glob("query-*.jsonl"))


def test_query_logs_llm_calls_when_llm_logging_is_on(tmp_path: Path, vault_repo: Path) -> None:
    svc = _services(tmp_path, vault_repo, llm_logging=True, client_override=_ScriptedClient())

    svc.query("work", "When was Acme founded?")

    (log_file,) = _query_logs(tmp_path)
    records = [json.loads(line) for line in log_file.read_text().splitlines()]
    assert len(records) == 2
    assert records[0]["role"] == "answer"
    assert "When was Acme founded?" in json.dumps(records[0]["prompt"])
    assert records[0]["tool_calls"] == [{"name": "ls", "arguments": {"path": "."}}]
    assert records[1]["response"] == "I don't know."


def test_query_writes_no_llm_log_when_llm_logging_is_off(tmp_path: Path, vault_repo: Path) -> None:
    svc = _services(tmp_path, vault_repo, client_override=_ScriptedClient())

    svc.query("work", "anything?")

    assert not (tmp_path / "state" / "llm").exists()


def test_query_stage_log_names_the_llm_log_file(
    tmp_path: Path, vault_repo: Path, caplog: pytest.LogCaptureFixture
) -> None:
    svc = _services(tmp_path, vault_repo, llm_logging=True, client_override=_ScriptedClient())

    with caplog.at_level(logging.INFO, logger="groundtruth.jobs"):
        svc.query("work", "anything?")

    (log_file,) = _query_logs(tmp_path)
    stage_ids = [
        r.groundtruth["job_id"]  # type: ignore[attr-defined]
        for r in caplog.records
        if r.name == "groundtruth.jobs" and r.groundtruth["stage"] == "query"  # type: ignore[attr-defined]
    ]
    assert stage_ids == [log_file.stem]
    assert log_file.stem.startswith("query-")


def test_a_failing_log_write_does_not_change_the_query_result(
    tmp_path: Path, vault_repo: Path
) -> None:
    expected = _services(tmp_path / "off", vault_repo, client_override=_ScriptedClient())
    baseline = expected.query("work", "anything?")

    svc = _services(
        tmp_path / "on", vault_repo, llm_logging=True, client_override=_ScriptedClient()
    )
    (tmp_path / "on" / "state").mkdir(parents=True, exist_ok=True)
    (tmp_path / "on" / "state" / "llm").write_text("not a directory")  # mkdir/open will fail

    assert svc.query("work", "anything?") == baseline


def test_query_with_log_returns_the_id_of_the_log_file(tmp_path: Path, vault_repo: Path) -> None:
    svc = _services(tmp_path, vault_repo, llm_logging=True, client_override=_ScriptedClient())

    _, log_id = svc.query_with_log("work", "anything?")

    assert log_id is not None and log_id.startswith("query-")
    assert (tmp_path / "state" / "llm" / f"{log_id}.jsonl").is_file()


def test_query_with_log_returns_no_id_when_logging_is_off(tmp_path: Path, vault_repo: Path) -> None:
    svc = _services(tmp_path, vault_repo, client_override=_ScriptedClient())

    _, log_id = svc.query_with_log("work", "anything?")

    assert log_id is None


def test_the_log_record_names_the_vault(tmp_path: Path, vault_repo: Path) -> None:
    svc = _services(tmp_path, vault_repo, llm_logging=True, client_override=_ScriptedClient())

    _, log_id = svc.query_with_log("work", "anything?")

    first = (tmp_path / "state" / "llm" / f"{log_id}.jsonl").read_text().splitlines()[0]
    assert json.loads(first)["vault"] == "work"
