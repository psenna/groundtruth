"""Read-only vault tools shared by both pipelines: ``ls``, ``grep``, ``read`` (spec §8.1).

These are the *only* vault access an agent gets. They are structurally incapable
of writing, moving or deleting — that is invariant 1, enforced here, not by
convention. Every path argument routes through ``resolve_in_vault`` (#7) and every
call is charged to the budget (#12); once the budget is exhausted, calls refuse.
"""

from __future__ import annotations

import copy
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any, ClassVar

from ..storage.paths import resolve_in_vault
from .budget import Budget

#: Returned (not raised) by any tool once the budget is spent.
BUDGET_EXHAUSTED = "[budget exhausted: no further tool calls permitted]"

#: Longest ``grep`` pattern that is executed. A tool-usability guard, not a §8.2
#: budget limit: it stops a model from growing one alternation call after call.
GREP_MAX_PATTERN_CHARS = 200

#: Consecutive empty ``grep`` results after which the caller's hint is appended.
NO_MATCH_STREAK_FOR_HINT = 3

_MD_GLOB = "*.md"


class ReadOnlyTools:
    """A read-only view of one vault, metered by a :class:`Budget`."""

    def __init__(
        self,
        vault_root: Path | str,
        budget: Budget,
        *,
        stop_hint: str | None = None,
        repeat_hint: str | None = None,
        show_remaining: bool = False,
        vault_wide_grep: bool = False,
        converge_after: int | None = None,
    ) -> None:
        self._root = Path(vault_root).resolve()
        self.budget = budget
        self._stop_hint = stop_hint
        self._repeat_hint = repeat_hint
        #: End every charged result with the number of tool calls left (#191).
        self._show_remaining = show_remaining
        #: Offer grep without ``path`` and ignore one sent anyway (#193): the survey
        #: otherwise re-runs a vault-wide grep folder by folder and file by file.
        self._vault_wide_grep = vault_wide_grep
        self._empty_streak = 0
        self._seen_greps: set[tuple[str, str]] = set()
        #: §7.4 convergence: after this many calls in a row that surface no note
        #: not seen before, the survey has searched enough. ``None`` never converges.
        self._converge_after = converge_after
        self._seen_notes: set[str] = set()
        self._surfaced: set[str] = set()
        self._quiet_streak = 0

    @property
    def converged(self) -> bool:
        return self._converge_after is not None and self._quiet_streak >= self._converge_after

    def _surface(self, rel: str) -> None:
        if rel != "schema.md":
            self._surfaced.add(rel)

    @property
    def schemas(self) -> list[dict[str, Any]]:
        if not self._vault_wide_grep:
            return self.TOOL_SCHEMAS
        schemas = copy.deepcopy(self.TOOL_SCHEMAS)
        for schema in schemas:
            if schema["function"]["name"] == "grep":
                schema["function"]["parameters"]["properties"].pop("path", None)
        return schemas

    def _resolve(self, path: str) -> Path:
        if path in ("", "."):
            return self._root
        return resolve_in_vault(self._root, path)

    def _charge(self) -> bool:
        if self.budget.exhausted:
            return False
        self.budget.record_tool_call()
        return True

    def _iter_markdown(self, base: Path) -> list[Path]:
        if base.is_file():
            return [base] if base.suffix == ".md" else []
        return sorted(p for p in base.rglob(_MD_GLOB) if p.is_file() and not p.is_symlink())

    def ls(self, path: str = ".") -> str:
        if not self._charge():
            return BUDGET_EXHAUSTED
        target = self._resolve(path)
        if not target.is_dir():
            return f"not a directory: {path}"
        entries = []
        for child in sorted(target.iterdir()):
            if child.is_symlink():
                continue
            entries.append(f"{child.name}/" if child.is_dir() else child.name)
            if child.is_file() and child.suffix == ".md":
                self._surface(child.relative_to(self._root).as_posix())
        return "\n".join(entries) if entries else "(empty)"

    def grep(self, pattern: str, path: str = ".") -> str:
        if not self._charge():
            return BUDGET_EXHAUSTED
        if len(pattern) > GREP_MAX_PATTERN_CHARS:
            return (
                f"pattern too long ({len(pattern)} chars, max {GREP_MAX_PATTERN_CHARS}): "
                "search for 1-3 keywords instead of long alternations"
            )
        try:
            regex = re.compile(pattern)
        except re.error as exc:
            return f"invalid pattern: {exc}"

        path_ignored = self._vault_wide_grep and path not in ("", ".")
        if self._vault_wide_grep:
            path = "."
        base = self._resolve(path)
        repeated = (pattern, path) in self._seen_greps
        self._seen_greps.add((pattern, path))
        raw_matches: list[str] = []
        match_files: list[str] = []
        for file in self._iter_markdown(base):
            rel = file.relative_to(self._root).as_posix()
            for lineno, line in enumerate(file.read_text(encoding="utf-8").splitlines(), start=1):
                if regex.search(line):
                    raw_matches.append(f"{rel}:{lineno}: {line}")
                    match_files.append(rel)

        self._empty_streak = 0 if raw_matches else self._empty_streak + 1
        clamped = self.budget.clamp_matches(raw_matches)
        for rel in match_files[: len(clamped.value)]:
            self._surface(rel)
        body = "\n".join(clamped.value) if clamped.value else "(no matches)"
        bounded = self.budget.clamp_grep_output(body)
        text = bounded.value
        notes = []
        if clamped.truncated:
            notes.append(f"{len(raw_matches) - len(clamped.value)} more matches omitted")
        if bounded.truncated:
            notes.append("output truncated at grep_max_bytes")
        if notes:
            text += "\n... [truncated: " + "; ".join(notes) + "]"
        if self._empty_streak >= NO_MATCH_STREAK_FOR_HINT and self._stop_hint:
            text += "\n" + self._stop_hint
        if repeated and self._repeat_hint:
            text += "\n" + self._repeat_hint
        if path_ignored:
            text += "\n(path ignored: grep is vault-wide in this step)"
        return text

    def read(self, path: str) -> str:
        if not self._charge():
            return BUDGET_EXHAUSTED
        target = self._resolve(path)
        if target.is_symlink() or not target.is_file():
            return f"no such file: {path}"
        self._surface(target.relative_to(self._root).as_posix())
        clamped = self.budget.clamp_read(target.read_text(encoding="utf-8"))
        if clamped.truncated:
            return clamped.value + "\n[... truncated at read_max_bytes ...]"
        return clamped.value

    def dispatch(self, name: str, arguments: dict[str, Any]) -> str:
        if name not in _DISPATCH:
            return f"unknown tool: {name}"
        self._surfaced = set()
        result = _DISPATCH[name](self, arguments)
        new = self._surfaced - self._seen_notes
        self._seen_notes |= self._surfaced
        self._quiet_streak = 0 if new else self._quiet_streak + 1
        if self._show_remaining and result != BUDGET_EXHAUSTED:
            left = max(0, self.budget.limits.max_tool_calls - self.budget.tool_calls)
            result += f"\n({left} tool calls left)"
        return result

    TOOL_SCHEMAS: ClassVar[list[dict[str, Any]]] = [
        {
            "type": "function",
            "function": {
                "name": "ls",
                "description": "List the entries of a directory inside the vault.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "Vault-relative directory. Defaults to the vault root.",
                        }
                    },
                    "required": [],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "grep",
                "description": (
                    "Search note text for a Python regular expression. Use short "
                    "keyword patterns (1-3 keywords; patterns over "
                    f"{GREP_MAX_PATTERN_CHARS} characters are refused), not long "
                    "alternations. Returns '<path>:<line>: <text>' matches; "
                    "truncation is always noted."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "pattern": {
                            "type": "string",
                            "description": "A Python regular expression.",
                        },
                        "path": {
                            "type": "string",
                            "description": "Vault-relative path. Defaults to the root.",
                        },
                    },
                    "required": ["pattern"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "read",
                "description": (
                    "Return the full text of one note. Output is capped at "
                    "read_max_bytes with an explicit truncation marker."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "Vault-relative note path."}
                    },
                    "required": ["path"],
                },
            },
        },
    ]


_DISPATCH: dict[str, Callable[[ReadOnlyTools, dict[str, Any]], str]] = {
    "ls": lambda t, a: t.ls(a.get("path", ".")),
    "grep": lambda t, a: t.grep(a["pattern"], a.get("path", ".")),
    "read": lambda t, a: t.read(a["path"]),
}


__all__ = [
    "BUDGET_EXHAUSTED",
    "GREP_MAX_PATTERN_CHARS",
    "NO_MATCH_STREAK_FOR_HINT",
    "ReadOnlyTools",
]
