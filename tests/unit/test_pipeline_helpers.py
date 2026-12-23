from __future__ import annotations

from groundtruth.ingest.pipeline import (
    _SURVEY_INSTRUCTION,
    _SURVEY_MAX_LISTING_BYTES,
    _SURVEY_MAX_PATHS,
    _note_path_listing,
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
        assert len(lines) == 1000
        assert lines[0] == "- f/0000.md"
        assert lines == sorted(lines)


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
