"""Candidate shortlist for the survey (spec §7.4, #178)."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

from groundtruth.retrieval.shortlist import rank_notes, render_shortlist


def _vault(tmp_path: Path, notes: Mapping[str, tuple[list[str], str | None, str]]) -> Path:
    """``notes``: path -> (tags, summary or None, body)."""
    root = tmp_path / "vault"
    for rel, (tags, summary, body) in notes.items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        summary_line = f"summary: {summary}\n" if summary else ""
        target.write_text(
            f"---\ntitle: {Path(rel).stem}\ntags: [{', '.join(tags)}]\n{summary_line}"
            f"sources: []\ncreated: 2026-01-01\nupdated: 2026-01-01\n---\n\n{body}\n"
        )
    return root


def _paths(ranked: list) -> list[str]:  # type: ignore[type-arg]
    return [c.path for c in ranked]


class TestRanking:
    def test_every_note_is_ranked_once(self, tmp_path: Path) -> None:
        notes = {f"a/N{i}.md": (["x"], None, "Body.") for i in range(5)}
        root = _vault(tmp_path, notes)
        ranked = rank_notes(root, set(notes), "unrelated text")
        assert sorted(_paths(ranked)) == sorted(notes)

    def test_a_title_match_ranks_first(self, tmp_path: Path) -> None:
        root = _vault(
            tmp_path,
            {
                "services/Billing.md": (["service"], None, "Body."),
                "services/Search.md": (["service"], None, "Body."),
            },
        )
        ranked = rank_notes(
            root, {"services/Billing.md", "services/Search.md"}, "The billing team moved."
        )
        assert _paths(ranked)[0] == "services/Billing.md"

    def test_a_rare_tag_outweighs_a_common_one(self, tmp_path: Path) -> None:
        notes = {f"x/Common{i}.md": (["booking"], None, "Body.") for i in range(6)}
        notes["x/Rare.md"] = (["data-retention"], None, "Body.")
        root = _vault(tmp_path, notes)
        ranked = rank_notes(root, set(notes), "A booking change to data retention rules.")
        assert _paths(ranked)[0] == "x/Rare.md"

    def test_summary_words_count(self, tmp_path: Path) -> None:
        root = _vault(
            tmp_path,
            {
                "a/One.md": (["t"], "Covers failover of the primary database cluster.", "Body."),
                "a/Two.md": (["t"], "Covers the onboarding checklist for new hires.", "Body."),
            },
        )
        ranked = rank_notes(
            root, {"a/One.md", "a/Two.md"}, "We changed how cluster failover works."
        )
        assert _paths(ranked)[0] == "a/One.md"

    def test_a_note_without_summary_is_ranked_by_its_first_line(self, tmp_path: Path) -> None:
        root = _vault(
            tmp_path,
            {
                "a/One.md": (["t"], None, "# Heading\n\nFailover of the database cluster."),
                "a/Two.md": (["t"], None, "Onboarding checklist for new hires."),
            },
        )
        ranked = rank_notes(root, {"a/One.md", "a/Two.md"}, "cluster failover changed")
        assert _paths(ranked)[0] == "a/One.md"
        assert ranked[0].description == "Failover of the database cluster."

    def test_ties_are_broken_by_path_so_the_order_is_stable(self, tmp_path: Path) -> None:
        notes = {p: (["x"], None, "Body.") for p in ("b/B.md", "a/A.md", "c/C.md")}
        root = _vault(tmp_path, notes)
        assert _paths(rank_notes(root, set(notes), "nothing shared")) == [
            "a/A.md",
            "b/B.md",
            "c/C.md",
        ]

    def test_an_unreadable_note_is_skipped(self, tmp_path: Path) -> None:
        root = _vault(tmp_path, {"a/Good.md": (["x"], None, "Body.")})
        (root / "a" / "Bad.md").write_text("no frontmatter here\n")
        ranked = rank_notes(root, {"a/Good.md", "a/Bad.md"}, "text")
        assert _paths(ranked) == ["a/Good.md"]

    def test_an_empty_vault_ranks_nothing(self, tmp_path: Path) -> None:
        (tmp_path / "vault").mkdir()
        assert rank_notes(tmp_path / "vault", set(), "text") == []


class TestRendering:
    def test_lists_path_tags_and_summary_and_says_it_is_not_complete(self, tmp_path: Path) -> None:
        root = _vault(tmp_path, {"a/One.md": (["db", "ops"], "Database failover runbook.", "B.")})
        out = render_shortlist(rank_notes(root, {"a/One.md"}, "failover"))
        assert "a/One.md" in out
        assert "db, ops" in out
        assert "Database failover runbook." in out
        assert "not a complete" in out
        assert "grep" in out


def test_the_shortlist_asks_for_one_subject_grep_not_a_sweep(tmp_path: Path) -> None:
    """#191: the old wording sent the survey hunting for every mention."""
    root = _vault(tmp_path, {"a/One.md": (["db"], "Database failover runbook.", "B.")})
    out = render_shortlist(rank_notes(root, {"a/One.md"}, "failover"))
    assert "elsewhere" not in out
    assert "grep the main subject once" in out
