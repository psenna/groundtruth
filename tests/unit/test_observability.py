from __future__ import annotations

import json
import logging
import os
from pathlib import Path

import pytest

from groundtruth.observability import (
    STAGE_LOGGER,
    LLMCallLog,
    LoggingLLMClient,
    log_stage,
)

SECRET = "sk-DEADBEEF0123456789ABCDEF"


class _Resp:
    def __init__(self) -> None:
        self.model = "m"
        self.text = f"answer mentioning {SECRET}"
        self.tool_calls: list = []

        class _U:
            prompt_tokens, completion_tokens, total_tokens = 11, 7, 18

        self.usage = _U()


class _Inner:
    def complete(self, role, messages, **kw):  # type: ignore[no-untyped-def]
        return _Resp()


class TestStageLog:
    def test_emits_a_structured_record_per_transition(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        with caplog.at_level(logging.INFO, logger="groundtruth.jobs"):
            log_stage("01JOB", "work", "retrieval", "start")
            log_stage("01JOB", "work", "commit", "end", seconds=1.2)
        records = [r for r in caplog.records if r.name == "groundtruth.jobs"]
        assert len(records) == 2
        assert records[0].groundtruth["stage"] == "retrieval"
        assert records[1].groundtruth["seconds"] == 1.2

    def test_stage_log_fields_are_redacted(self, caplog: pytest.LogCaptureFixture) -> None:
        with caplog.at_level(logging.INFO, logger="groundtruth.jobs"):
            log_stage("01JOB", "work", "llm", "failed", error=f"boom {SECRET}")
        assert SECRET not in caplog.records[-1].groundtruth["error"]


class TestLLMCallLog:
    def test_off_by_default(self, tmp_path: Path) -> None:
        log = LLMCallLog(tmp_path)
        assert log.enabled is False
        log.record("01JOB", role="tag", model="m", prompt=["p"], response_text="r")
        assert not (tmp_path / "llm").exists()

    def test_when_enabled_writes_jsonl_at_the_spec_path(self, tmp_path: Path) -> None:
        log = LLMCallLog(tmp_path, enabled=True)
        log.record("01JOB", role="tag", model="m", prompt=["hi"], response_text="ok")
        log.record("01JOB", role="reduce", model="m", prompt=["hi2"], response_text="ok2")
        lines = (tmp_path / "llm" / "01JOB.jsonl").read_text().splitlines()
        assert len(lines) == 2
        assert json.loads(lines[0])["role"] == "tag"

    def test_no_secret_in_the_llm_log(self, tmp_path: Path) -> None:
        log = LLMCallLog(tmp_path, enabled=True)
        log.record(
            "01JOB",
            role="answer",
            model="m",
            prompt=[{"role": "user", "content": f"my token is {SECRET}"}],
            response_text=f"and again {SECRET}",
        )
        text = (tmp_path / "llm" / "01JOB.jsonl").read_text()
        assert SECRET not in text
        assert "[redacted]" in text

    def test_logging_failure_never_raises(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        log = LLMCallLog(tmp_path / "state", enabled=True)
        log._dir = tmp_path / "nope" / "x"  # type: ignore[attr-defined]
        (tmp_path / "nope").write_text("i am a file, not a dir")  # mkdir will fail
        with caplog.at_level(logging.WARNING):
            log.record("01JOB", role="tag", model="m", prompt=["p"], response_text="r")
        assert any("log write failed" in r.message for r in caplog.records)


class TestLoggingLLMClient:
    def test_wraps_and_records_each_call(self, tmp_path: Path) -> None:
        call_log = LLMCallLog(tmp_path, enabled=True)
        client = LoggingLLMClient(_Inner(), call_log, "01JOB")
        response = client.complete("answer", [{"role": "user", "content": "q"}])
        assert response.text
        record = json.loads((tmp_path / "llm" / "01JOB.jsonl").read_text().splitlines()[0])
        assert record["role"] == "answer"
        assert record["usage"]["total_tokens"] == 18
        assert SECRET not in json.dumps(record)


def test_stage_logger_name() -> None:
    assert STAGE_LOGGER.name == "groundtruth.jobs"


JOB = "a" * 32
QUERY = "query-" + "b" * 32


class TestLogReading:
    def _write(self, tmp_path: Path, log_id: str, *, vault: str | None, ts: int) -> None:
        log = LLMCallLog(tmp_path, enabled=True)
        log.record(log_id, role="answer", model="m", prompt=["p"], response_text="r", vault=vault)
        os.utime(tmp_path / "llm" / f"{log_id}.jsonl", (ts, ts))

    def test_record_carries_the_vault(self, tmp_path: Path) -> None:
        self._write(tmp_path, JOB, vault="work", ts=1)
        line = (tmp_path / "llm" / f"{JOB}.jsonl").read_text().splitlines()[0]
        assert json.loads(line)["vault"] == "work"

    def test_list_is_newest_first_with_kind_vault_and_size(self, tmp_path: Path) -> None:
        self._write(tmp_path, JOB, vault="work", ts=1_700_000_000)
        self._write(tmp_path, QUERY, vault="other", ts=1_700_000_500)
        items = LLMCallLog(tmp_path, enabled=True).list_logs(limit=10)
        assert [i.id for i in items] == [QUERY, JOB]
        assert [i.kind for i in items] == ["query", "ingest"]
        assert [i.vault for i in items] == ["other", "work"]
        assert items[0].size_bytes == (tmp_path / "llm" / f"{QUERY}.jsonl").stat().st_size
        assert items[0].modified.startswith("2023-11-14")

    def test_list_honours_the_limit(self, tmp_path: Path) -> None:
        self._write(tmp_path, JOB, vault="work", ts=1)
        self._write(tmp_path, QUERY, vault="work", ts=2)
        assert [i.id for i in LLMCallLog(tmp_path, enabled=True).list_logs(limit=1)] == [QUERY]

    def test_list_ignores_foreign_files_and_tolerates_unreadable_ones(self, tmp_path: Path) -> None:
        self._write(tmp_path, JOB, vault="work", ts=1)
        (tmp_path / "llm" / "notes.txt").write_text("x")
        (tmp_path / "llm" / ("c" * 32 + ".jsonl")).write_text("not json\n")
        items = LLMCallLog(tmp_path, enabled=True).list_logs(limit=10)
        assert {i.id for i in items} == {JOB, "c" * 32}
        assert next(i for i in items if i.id == "c" * 32).vault is None

    def test_list_without_a_log_directory_is_empty(self, tmp_path: Path) -> None:
        assert LLMCallLog(tmp_path, enabled=True).list_logs(limit=10) == []

    @pytest.mark.parametrize(
        "bad", ["../x", "a" * 31, "A" * 32, f"{JOB}.jsonl", "query-", "x/" + JOB]
    )
    def test_path_for_rejects_malformed_ids(self, tmp_path: Path, bad: str) -> None:
        with pytest.raises(ValueError):
            LLMCallLog(tmp_path, enabled=True).path_for(bad)

    def test_path_for_returns_the_file_inside_the_llm_dir(self, tmp_path: Path) -> None:
        path = LLMCallLog(tmp_path, enabled=True).path_for(QUERY)
        assert path == tmp_path / "llm" / f"{QUERY}.jsonl"
