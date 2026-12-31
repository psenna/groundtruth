from __future__ import annotations

from pathlib import Path

import pytest

from groundtruth.retrieval.budget import Budget, BudgetLimits
from groundtruth.retrieval.tools import (
    BUDGET_EXHAUSTED,
    GREP_MAX_PATTERN_CHARS,
    NO_MATCH_STREAK_FOR_HINT,
    ReadOnlyTools,
)
from groundtruth.storage.paths import UnsafePathError

pytestmark = pytest.mark.integration


@pytest.fixture
def vault(tmp_path: Path) -> Path:
    root = tmp_path / "work" / "vault"
    (root / "companies").mkdir(parents=True)
    (root / "companies" / "Acme.md").write_text(
        "---\ntitle: Acme\ntags: [company]\nsources: []\n"
        "created: 2026-01-01\nupdated: 2026-01-01\n---\n\n"
        "Acme ships widgets.\nAcme was founded in 1996.\n"
    )
    (root / "schema.md").write_text("# Schema\n")
    return root


def _tools(vault: Path, **limit_overrides: int) -> ReadOnlyTools:
    return ReadOnlyTools(vault, Budget(BudgetLimits(**limit_overrides)))


class TestToolSurface:
    def test_exactly_three_read_only_tools(self, vault: Path) -> None:
        names = {schema["function"]["name"] for schema in ReadOnlyTools.TOOL_SCHEMAS}
        assert names == {"ls", "grep", "read"}

    def test_no_write_move_or_delete_tool(self, vault: Path) -> None:
        names = {schema["function"]["name"] for schema in ReadOnlyTools.TOOL_SCHEMAS}
        for forbidden in ("write", "create", "update", "delete", "move", "rm", "put"):
            assert forbidden not in names

    def test_schemas_are_llm_shaped(self, vault: Path) -> None:
        for schema in ReadOnlyTools.TOOL_SCHEMAS:
            assert schema["type"] == "function"
            assert set(schema["function"]) >= {"name", "description", "parameters"}
            assert schema["function"]["parameters"]["type"] == "object"


class TestLs:
    def test_lists_directory_inside_vault(self, vault: Path) -> None:
        out = _tools(vault).ls("companies")
        assert "Acme.md" in out

    def test_lists_vault_root(self, vault: Path) -> None:
        out = _tools(vault).ls(".")
        assert "companies/" in out
        assert "schema.md" in out

    def test_refuses_path_outside_vault(self, vault: Path) -> None:
        with pytest.raises(UnsafePathError):
            _tools(vault).ls("..")


class TestGrep:
    def test_returns_path_and_line_numbers(self, vault: Path) -> None:
        out = _tools(vault).grep("founded")
        assert "companies/Acme.md:10:" in out  # line 10 of the file
        assert "founded in 1996" in out

    def test_truncates_at_max_matches_and_says_so(self, vault: Path) -> None:
        (vault / "many.md").write_text("hit\n" * 20)
        out = _tools(vault, grep_max_matches=3).grep("hit")
        assert out.count("\n") <= 6
        assert "truncat" in out.lower()

    def test_truncates_at_max_bytes_and_says_so(self, vault: Path) -> None:
        (vault / "big.md").write_text("match here\n" * 500)
        out = _tools(vault, grep_max_bytes=80).grep("match")
        assert len(out.encode()) < 400
        assert "truncat" in out.lower()

    def test_pattern_at_the_limit_still_runs(self, vault: Path) -> None:
        pattern = "founded" + "x?" * ((GREP_MAX_PATTERN_CHARS - len("founded")) // 2)
        assert len(pattern) <= GREP_MAX_PATTERN_CHARS
        pattern = pattern.ljust(GREP_MAX_PATTERN_CHARS, "?")
        assert len(pattern) == GREP_MAX_PATTERN_CHARS
        assert "founded in 1996" in _tools(vault).grep(pattern)

    def test_pattern_over_the_limit_is_refused_with_guidance(self, vault: Path) -> None:
        pattern = "founded" + "?" * (GREP_MAX_PATTERN_CHARS + 1 - len("founded"))
        assert len(pattern) == GREP_MAX_PATTERN_CHARS + 1
        out = _tools(vault).grep(pattern)
        assert out == (
            f"pattern too long ({GREP_MAX_PATTERN_CHARS + 1} chars, max "
            f"{GREP_MAX_PATTERN_CHARS}): search for 1-3 keywords instead of long alternations"
        )
        assert "founded in 1996" not in out

    def test_refusal_consumes_one_tool_call(self, vault: Path) -> None:
        tools = _tools(vault, max_tool_calls=2)
        tools.grep("a" * (GREP_MAX_PATTERN_CHARS + 1))
        assert tools.budget.tool_calls == 1
        tools.grep("a" * (GREP_MAX_PATTERN_CHARS + 1))
        assert tools.budget.tool_calls == 2
        assert tools.grep("a" * (GREP_MAX_PATTERN_CHARS + 1)) == BUDGET_EXHAUSTED
        assert tools.budget.tool_calls == 2

    def test_schema_description_asks_for_short_keyword_patterns(self) -> None:
        grep = next(t for t in ReadOnlyTools.TOOL_SCHEMAS if t["function"]["name"] == "grep")
        description = grep["function"]["description"]
        assert "short keyword" in description
        assert str(GREP_MAX_PATTERN_CHARS) in description

    def test_traversal_is_refused(self, vault: Path) -> None:
        with pytest.raises(UnsafePathError):
            _tools(vault).grep("x", "../../etc")


HINT = "STOP SEARCHING"


def _hinted(vault: Path, **limit_overrides: int) -> ReadOnlyTools:
    return ReadOnlyTools(vault, Budget(BudgetLimits(**limit_overrides)), stop_hint=HINT)


class TestEmptyGrepStreakHint:
    def test_hint_appears_from_the_threshold_on(self, vault: Path) -> None:
        tools = _hinted(vault)
        for _ in range(NO_MATCH_STREAK_FOR_HINT - 1):
            assert tools.grep("zzz") == "(no matches)"
        third = tools.grep("zzz")
        assert third == f"(no matches)\n{HINT}"
        assert tools.grep("yyy") == f"(no matches)\n{HINT}"

    def test_a_match_resets_the_streak(self, vault: Path) -> None:
        tools = _hinted(vault)
        for _ in range(NO_MATCH_STREAK_FOR_HINT):
            tools.grep("zzz")
        assert HINT not in tools.grep("founded")
        assert tools.grep("zzz") == "(no matches)"

    def test_refused_greps_neither_count_nor_reset(self, vault: Path) -> None:
        tools = _hinted(vault)
        for _ in range(NO_MATCH_STREAK_FOR_HINT - 1):
            tools.grep("zzz")
        tools.grep("(")  # invalid pattern
        tools.grep("a" * (GREP_MAX_PATTERN_CHARS + 1))  # too long
        assert tools.grep("zzz").endswith(HINT)

    def test_ls_and_read_do_not_touch_the_streak(self, vault: Path) -> None:
        tools = _hinted(vault)
        for _ in range(NO_MATCH_STREAK_FOR_HINT - 1):
            tools.grep("zzz")
        tools.ls(".")
        tools.read("companies/Acme.md")
        assert tools.grep("zzz").endswith(HINT)

    def test_no_hint_configured_leaves_output_unchanged(self, vault: Path) -> None:
        tools = _tools(vault)
        for _ in range(NO_MATCH_STREAK_FOR_HINT + 2):
            assert tools.grep("zzz") == "(no matches)"


class TestRead:
    def test_returns_content(self, vault: Path) -> None:
        out = _tools(vault).read("companies/Acme.md")
        assert "Acme ships widgets." in out

    def test_truncates_with_explicit_marker(self, vault: Path) -> None:
        (vault / "long.md").write_text("x" * 5000)
        out = _tools(vault, read_max_bytes=100).read("long.md")
        assert len(out.encode()) < 400
        assert "truncat" in out.lower()

    def test_missing_file_message(self, vault: Path) -> None:
        out = _tools(vault).read("companies/Ghost.md")
        assert "Ghost.md" in out

    def test_traversal_is_refused(self, vault: Path) -> None:
        with pytest.raises(UnsafePathError):
            _tools(vault).read("../secrets.md")


class TestBudget:
    def test_every_tool_decrements_budget(self, vault: Path) -> None:
        tools = _tools(vault, max_tool_calls=30)
        budget = tools.budget
        tools.ls(".")
        tools.grep("Acme")
        tools.read("companies/Acme.md")
        assert budget.tool_calls == 3

    def test_exhausted_budget_refuses_without_executing(self, vault: Path) -> None:
        tools = _tools(vault, max_tool_calls=1)
        assert tools.ls(".") != BUDGET_EXHAUSTED
        assert tools.ls(".") == BUDGET_EXHAUSTED
        assert tools.grep("Acme") == BUDGET_EXHAUSTED
        assert tools.read("companies/Acme.md") == BUDGET_EXHAUSTED
        assert tools.budget.tool_calls == 1  # the refused calls did not count


REPEAT = "YOU ALREADY RAN THIS"


def _repeating(vault: Path, **kwargs: str) -> ReadOnlyTools:
    return ReadOnlyTools(vault, Budget(BudgetLimits()), **kwargs)


class TestRepeatedGrepHint:
    def test_first_call_has_no_hint_and_an_identical_second_has_it(self, vault: Path) -> None:
        tools = _repeating(vault, repeat_hint=REPEAT)
        first = tools.grep("Acme")
        second = tools.grep("Acme")
        assert REPEAT not in first
        assert second.startswith(first)
        assert second.endswith(REPEAT)

    def test_hint_also_applies_to_empty_results(self, vault: Path) -> None:
        tools = _repeating(vault, repeat_hint=REPEAT)
        tools.grep("zzz")
        assert tools.grep("zzz").endswith(REPEAT)

    def test_different_pattern_or_path_is_not_a_repeat(self, vault: Path) -> None:
        tools = _repeating(vault, repeat_hint=REPEAT)
        tools.grep("Acme")
        assert REPEAT not in tools.grep("Globex")
        assert REPEAT not in tools.grep("Acme", "companies")

    def test_no_hint_without_repeat_hint(self, vault: Path) -> None:
        tools = _repeating(vault)
        tools.grep("Acme")
        assert tools.grep("Acme") == _repeating(vault).grep("Acme")

    def test_a_repeat_is_still_charged(self, vault: Path) -> None:
        tools = _repeating(vault, repeat_hint=REPEAT)
        tools.grep("Acme")
        tools.grep("Acme")
        assert tools.budget.tool_calls == 2

    def test_a_refused_pattern_is_not_remembered(self, vault: Path) -> None:
        tools = _repeating(vault, repeat_hint=REPEAT)
        long = "a" * (GREP_MAX_PATTERN_CHARS + 1)
        tools.grep(long)
        assert REPEAT not in tools.grep(long)


class TestRemainingCalls:
    """#191: the survey sees how many tool calls it has left."""

    def test_each_call_ends_with_the_count_left(self, vault: Path) -> None:
        tools = ReadOnlyTools(vault, Budget(BudgetLimits(max_tool_calls=5)), show_remaining=True)
        assert tools.dispatch("grep", {"pattern": "Acme"}).endswith("\n(4 tool calls left)")
        assert tools.dispatch("read", {"path": "schema.md"}).endswith("\n(3 tool calls left)")
        assert tools.dispatch("ls", {}).endswith("\n(2 tool calls left)")

    def test_off_by_default(self, vault: Path) -> None:
        tools = _tools(vault, max_tool_calls=5)
        assert "tool calls left" not in tools.dispatch("grep", {"pattern": "Acme"})

    def test_the_exhaustion_message_is_unchanged(self, vault: Path) -> None:
        tools = ReadOnlyTools(vault, Budget(BudgetLimits(max_tool_calls=1)), show_remaining=True)
        tools.dispatch("ls", {})
        assert tools.dispatch("ls", {}) == BUDGET_EXHAUSTED


NARROW = "YOUR VAULT-WIDE GREP ALREADY COVERED THIS"


class TestNarrowedGrepHint:
    """#191: re-running a vault-wide grep per folder or file adds nothing."""

    def test_a_path_scoped_repeat_of_a_vault_wide_grep_gets_the_hint(self, vault: Path) -> None:
        tools = _repeating(vault, narrow_hint=NARROW)
        tools.grep("Acme")
        assert tools.grep("Acme", "companies").endswith(NARROW)
        assert tools.grep("Acme", "companies/Acme.md").endswith(NARROW)

    def test_no_hint_without_a_prior_vault_wide_grep(self, vault: Path) -> None:
        tools = _repeating(vault, narrow_hint=NARROW)
        tools.grep("Globex")
        assert NARROW not in tools.grep("Acme", "companies")

    def test_the_vault_wide_grep_itself_has_no_hint(self, vault: Path) -> None:
        tools = _repeating(vault, narrow_hint=NARROW)
        tools.grep("Acme", "companies")
        assert NARROW not in tools.grep("Acme")

    def test_off_by_default(self, vault: Path) -> None:
        tools = _repeating(vault)
        tools.grep("Acme")
        assert tools.grep("Acme", "companies") == _repeating(vault).grep("Acme", "companies")

    def test_still_charged(self, vault: Path) -> None:
        tools = _repeating(vault, narrow_hint=NARROW)
        tools.grep("Acme")
        tools.grep("Acme", "companies")
        assert tools.budget.tool_calls == 2
