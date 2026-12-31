from __future__ import annotations

from pathlib import Path

from groundtruth.ingest.pipeline import (
    _ORGANIZE_MAX_NOTE_CHARS,
    _SURVEY_INSTRUCTION,
    _SURVEY_MAX_LISTING_BYTES,
    _SURVEY_MAX_PATHS,
    _note_path_listing,
    _note_texts_for_organize,
    _notes_named_by_survey,
    _retry_feedback,
    _survey_note_listing,
    _survey_prompt,
)
from groundtruth.ingest.schema import Schema
from groundtruth.ingest.validator import ValidationRejectionError


class TestRetryFeedback:
    def test_names_the_rule_the_note_and_the_detail(self) -> None:
        exc = ValidationRejectionError(
            "link_integrity", "projects/Acme.md", "dangling wikilink(s): projects/ghost"
        )
        msg = _retry_feedback(exc)
        assert "link_integrity" in msg
        assert "projects/Acme.md" in msg
        assert "projects/ghost" in msg
        assert "nothing was saved" in msg
        # tells the model to redo the whole batch, not patch one note
        assert "ENTIRE batch" in msg

    def test_carries_a_rule_specific_hint(self) -> None:
        collision = _retry_feedback(
            ValidationRejectionError("collision", "a/b.md", "create targets a note that exists")
        )
        assert "update_note" in collision

        link = _retry_feedback(
            ValidationRejectionError("link_integrity", "a/b.md", "dangling wikilink(s): x")
        )
        assert "plain text" in link

    def test_unknown_rule_still_produces_actionable_feedback(self) -> None:
        msg = _retry_feedback(ValidationRejectionError("some_new_rule", "a/b.md", "nope"))
        assert "some_new_rule" in msg
        assert "Redo" in msg

    def test_folder_rejection_lists_the_declared_folders(self) -> None:
        schema = Schema(folders=["projects", "projects/x", "architecture"], tag_guidance="", raw="")
        msg = _retry_feedback(
            ValidationRejectionError("folder", "projects/x/ci/n.md", "folder 'projects/x/ci' ..."),
            schema,
        )
        assert "architecture, projects, projects/x" in msg  # sorted, verbatim
        assert "sub-folder" in msg

    def test_folder_rejection_without_schema_still_works(self) -> None:
        msg = _retry_feedback(ValidationRejectionError("folder", "x/y.md", "nope"))
        assert "closest declared folder" in msg


class TestNotePathListing:
    def test_empty_vault_message(self) -> None:
        assert _note_path_listing(set()) == "(the vault has no notes yet)"

    def test_sorted_bulleted_and_capped(self) -> None:
        listing = _note_path_listing({f"f/{i:04d}.md" for i in range(1200)})
        lines = listing.splitlines()
        assert len(lines) == 1001
        assert lines[0] == "- f/0000.md"
        assert lines[:1000] == sorted(lines[:1000])

    def test_cut_listing_says_how_many_notes_are_not_shown(self) -> None:
        listing = _note_path_listing({f"f/{i:04d}.md" for i in range(1200)})
        last = listing.splitlines()[-1]
        assert "200" in last
        assert "not shown" in last
        assert "listed" in last

    def test_listing_at_the_cap_has_no_notice(self) -> None:
        listing = _note_path_listing({f"f/{i:04d}.md" for i in range(1000)})
        assert len(listing.splitlines()) == 1000
        assert "not shown" not in listing


class TestSurveyPrompt:
    def test_instruction_gives_search_and_stopping_guidance(self) -> None:
        prompt = _survey_prompt("SRC", set())
        for phrase in (
            "1-3 short keywords",
            "same subject",
            "answer 'none'",
            "Do not repeat a search",
        ):
            assert phrase in prompt

    def test_lists_every_note_path(self) -> None:
        paths = {"companies/Acme Corp.md", "people/Zoë.md", "projects/Code Review.md"}
        prompt = _survey_prompt("SRC", paths)
        lines = prompt.splitlines()
        positions = [lines.index(p) for p in sorted(paths)]
        assert positions == sorted(positions)
        assert "The vault has 3 note(s). Vault-relative paths:" in lines
        assert not any("more note(s)" in line for line in lines)
        assert prompt.startswith(_SURVEY_INSTRUCTION)
        assert prompt.endswith("SRC")

    def test_empty_vault_says_no_notes_yet(self) -> None:
        assert "The vault has no notes yet." in _survey_prompt("SRC", set()).splitlines()

    def test_over_path_cap_truncates_with_count_line(self) -> None:
        paths = [f"f/{i:04d}.md" for i in range(_SURVEY_MAX_PATHS + 25)]
        lines = _survey_prompt("SRC", set(paths)).splitlines()
        for p in paths[:_SURVEY_MAX_PATHS]:
            assert p in lines
        assert f"f/{_SURVEY_MAX_PATHS:04d}.md" not in lines
        more = [line for line in lines if "25 more" in line]
        assert len(more) == 1
        assert "ls/grep" in more[0]

    def test_over_byte_cap_truncates_with_count_line(self) -> None:
        paths = {f"notes/{i:03d}-" + "x" * 190 + ".md" for i in range(100)}
        lines = _survey_note_listing(paths).splitlines()
        listed = [line for line in lines if line in paths]
        assert 0 < len(listed) < 100
        assert sum(len(line.encode()) + 1 for line in listed) <= _SURVEY_MAX_LISTING_BYTES
        assert listed == sorted(paths)[: len(listed)]
        used = sum(len(line.encode()) + 1 for line in listed)
        next_path = sorted(paths)[len(listed)]
        assert used + len(next_path.encode()) + 1 > _SURVEY_MAX_LISTING_BYTES  # packed full
        left_out = 100 - len(listed)
        assert any(line.startswith(f"... and {left_out} more note(s)") for line in lines)

    def test_a_single_path_over_the_byte_cap_is_counted_not_listed(self) -> None:
        huge = "notes/" + "x" * _SURVEY_MAX_LISTING_BYTES + ".md"
        lines = _survey_note_listing({huge, "a/b.md"}).splitlines()
        assert "a/b.md" in lines  # sorted first, so it still fits
        assert huge not in lines
        assert any(line.startswith("... and 1 more note(s)") for line in lines)
        only = _survey_note_listing({huge}).splitlines()
        assert huge not in only
        assert any(line.startswith("... and 1 more note(s)") for line in only)

    def test_source_text_is_kept_verbatim(self) -> None:
        text = "## Heading\n\nUse {{x}} as-is.\n"
        prompt = _survey_prompt(text, {"a/b.md"})
        assert prompt.endswith("## Text\n\n" + text)


def _vault_with_notes(tmp_path: Path, notes: dict[str, str]) -> Path:
    root = tmp_path / "vault"
    for rel, body in notes.items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            "---\ntitle: T\ntags: [a]\nsources: []\ncreated: 2026-01-01\n"
            f"updated: 2026-01-01\n---\n\n{body}\n"
        )
    return root


class TestNoteTextsForOrganize:
    def test_includes_only_notes_the_survey_named_and_drops_frontmatter(
        self, tmp_path: Path
    ) -> None:
        root = _vault_with_notes(
            tmp_path, {"p/A.md": "BODY-A", "p/B.md": "BODY-B", "p/C.md": "BODY-C"}
        )
        out = _note_texts_for_organize(
            root, {"p/A.md", "p/B.md", "p/C.md"}, "see `p/A.md` and p/C.md"
        )
        assert "BODY-A" in out and "BODY-C" in out
        assert "BODY-B" not in out
        assert "tags:" not in out and "sources:" not in out
        assert out.index("p/A.md") < out.index("p/C.md")

    def test_nothing_named_gives_an_empty_string(self, tmp_path: Path) -> None:
        root = _vault_with_notes(tmp_path, {"p/A.md": "BODY-A"})
        assert _note_texts_for_organize(root, {"p/A.md"}, "none") == ""

    def test_at_most_max_notes_are_shown(self, tmp_path: Path) -> None:
        names = {f"p/N{i:02}.md": f"BODY-{i:02}" for i in range(12)}
        root = _vault_with_notes(tmp_path, names)
        out = _note_texts_for_organize(root, set(names), " ".join(names), max_notes=10)
        assert sum(f"BODY-{i:02}" in out for i in range(12)) == 10

    def test_a_note_over_the_size_cap_is_not_shown_and_is_marked(self, tmp_path: Path) -> None:
        root = _vault_with_notes(tmp_path, {"p/Big.md": "x" * (_ORGANIZE_MAX_NOTE_CHARS + 1)})
        out = _note_texts_for_organize(root, {"p/Big.md"}, "p/Big.md")
        assert "xxxx" not in out
        assert "p/Big.md" in out
        assert "too long to show" in out

    def test_a_hub_note_of_nine_thousand_chars_is_shown_in_full(self, tmp_path: Path) -> None:
        # services/Billing.md was 9267 chars on benchmark/scale and was rewritten blind (#175)
        root = _vault_with_notes(tmp_path, {"services/Billing.md": "y" * 9000})
        out = _note_texts_for_organize(root, {"services/Billing.md"}, "services/Billing.md")
        assert "y" * 9000 in out
        assert "too long to show" not in out

    def test_notes_are_shown_in_the_order_the_survey_named_them(self, tmp_path: Path) -> None:
        names = {f"{d}/N.md": f"BODY-{d}" for d in ("apis", "decisions", "services")}
        root = _vault_with_notes(tmp_path, names)
        out = _note_texts_for_organize(
            root, set(names), "services/N.md, then apis/N.md, then decisions/N.md"
        )
        assert out.index("BODY-services") < out.index("BODY-apis") < out.index("BODY-decisions")

    def test_the_cap_keeps_the_first_named_not_the_first_alphabetically(
        self, tmp_path: Path
    ) -> None:
        names = {f"a/N{i}.md": f"BODY-A{i}" for i in range(3)} | {"services/Hub.md": "BODY-HUB"}
        root = _vault_with_notes(tmp_path, names)
        survey = "services/Hub.md " + " ".join(f"a/N{i}.md" for i in range(3))
        out = _note_texts_for_organize(root, set(names), survey, max_notes=2)
        assert "BODY-HUB" in out
        assert "BODY-A0" in out
        assert "BODY-A1" not in out

    def test_a_path_named_without_md_is_matched(self, tmp_path: Path) -> None:
        root = _vault_with_notes(tmp_path, {"services/Billing.md": "BODY-BILLING"})
        out = _note_texts_for_organize(root, {"services/Billing.md"}, "see [[services/Billing]]")
        assert "BODY-BILLING" in out

    def test_a_longer_path_is_not_also_read_as_its_prefix(self, tmp_path: Path) -> None:
        root = _vault_with_notes(
            tmp_path, {"apis/Billing.md": "BODY-SHORT", "apis/Billing REST API.md": "BODY-LONG"}
        )
        out = _note_texts_for_organize(
            root, {"apis/Billing.md", "apis/Billing REST API.md"}, "apis/Billing REST API.md"
        )
        assert "BODY-LONG" in out
        assert "BODY-SHORT" not in out


class TestNotesShownToOrganize:
    def test_returns_the_named_paths_in_mention_order_and_capped(self) -> None:
        existing = {"a/X.md", "b/Y.md", "c/Z.md"}
        assert _notes_named_by_survey(existing, "c/Z and a/X.md and b/Y", max_notes=2) == [
            "c/Z.md",
            "a/X.md",
        ]


def test_the_update_shrink_retry_feedback_points_at_the_current_text() -> None:
    from groundtruth.ingest.validator import ValidationRejectionError

    rejection = ValidationRejectionError("update_shrink", "p/A.md", "body shrank")
    feedback = _retry_feedback(rejection)
    assert "current text" in feedback
    assert "update_note replaces" in feedback


class TestSurveyStopsOnceFound:
    """#191: the survey is told when to stop after it has found the notes."""

    def test_instruction_says_to_answer_once_the_notes_are_found(self) -> None:
        prompt = _survey_prompt("SRC", set())
        for phrase in (
            "Once you have found the notes about this subject",
            "A grep without a path already shows every note",
            "Do not grep for each fact",
        ):
            assert phrase in prompt
