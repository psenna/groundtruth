"""Candidate shortlist: rank a vault's notes against an incoming text (spec §7.4).

The ranking **seeds** the survey agent loop; it never replaces it (ADR-3, as
amended by #178). It is deterministic and reads frontmatter only — tags, title,
``summary`` (or the body's first line when a note has none) — so it needs no
stored index: it is recomputed from the note files on every call.

Score of a note, summed:

- each of its tags that occurs in the text, weighted by the tag's rarity in the
  vault (a tag on most notes says little);
- the share of its title's words that occur in the text;
- the words its summary shares with the text, each weighted by rarity across the
  vault's summaries, normalized by the summary's length.

It lives in ``retrieval/`` because it is part of the one shared engine: recovery
can adopt it without a second implementation.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from ..errors import GroundtruthError
from ..models.note import SUMMARY_MAX_CHARS
from ..storage.notes import NoteRepository

#: Weight of a fully matching title, relative to one rare shared tag (~log N).
_TITLE_WEIGHT = 3.0
_STOPWORDS = frozenset(
    [
        "the",
        "a",
        "an",
        "and",
        "or",
        "of",
        "to",
        "in",
        "for",
        "on",
        "with",
        "by",
        "is",
        "are",
        "be",
        "at",
        "as",
        "from",
        "this",
        "that",
        "it",
        "its",
        "how",
        "what",
        "when",
        "who",
        "which",
        "their",
        "there",
        "was",
        "were",
        "has",
        "have",
        "had",
        "not",
        "but",
        "into",
        "about",
        "covers",
        "covering",
        "including",
        "plus",
    ]
)
_WORD = re.compile(r"[a-z0-9]+")


@dataclass(frozen=True)
class Candidate:
    path: str
    title: str
    tags: list[str]
    #: The note's ``summary``, or its first line when it has none.
    description: str
    score: float


def rank_notes(vault_dir: Path | str, paths: Iterable[str], text: str) -> list[Candidate]:
    """Every readable note in ``paths``, best match for ``text`` first.

    Ties (including every note that shares nothing with the text) are ordered by
    path, so the ranking is stable. A note whose frontmatter cannot be parsed is
    left out of the ranking; the survey can still find it with ``grep``.
    """
    repo = NoteRepository(Path(vault_dir))
    notes: list[tuple[str, str, list[str], str]] = []
    for path in sorted(paths):
        try:
            note = repo.read(path)
        except GroundtruthError:
            continue
        fm = note.frontmatter
        notes.append((path, fm.title, list(fm.tags), fm.summary or _first_line(note.body)))
    if not notes:
        return []

    n = len(notes)
    text_words = _words(text)
    tag_df = Counter(tag for _, _, tags, _ in notes for tag in set(tags))
    tags_in_text = {tag for tag in tag_df if _tag_in_text(tag, text.lower())}
    desc_words = {path: _words(desc) for path, _, _, desc in notes}
    word_df = Counter(w for words in desc_words.values() for w in words)

    def rarity(df: int) -> float:
        return math.log((n + 1) / (df + 0.5))

    ranked: list[Candidate] = []
    for path, title, tags, desc in notes:
        score = sum(rarity(tag_df[t]) for t in set(tags) if t in tags_in_text)
        title_words = _words(title)
        if title_words:
            score += _TITLE_WEIGHT * len(title_words & text_words) / len(title_words)
        shared = desc_words[path] & text_words
        if shared:
            score += sum(rarity(word_df[w]) for w in shared) / math.sqrt(len(desc_words[path]))
        ranked.append(Candidate(path, title, tags, desc, score))
    ranked.sort(key=lambda c: (-c.score, c.path))
    return ranked


def render_shortlist(candidates: list[Candidate]) -> str:
    """The survey prompt section for the top candidates (§7.4)."""
    if not candidates:
        return ""
    lines = [
        "## Likely candidates",
        "",
        "These notes are ranked by how well their tags, title and summary match the "
        "text, best first. It is a ranking to start from, not a complete answer: read "
        "a candidate to confirm it is about the same subject, and grep the main subject "
        "once to find notes that mention it — a change that touches many notes (a new "
        "process, a renamed service) shows up in that one vault-wide search.",
        "",
    ]
    for c in candidates:
        tags = ", ".join(c.tags) if c.tags else "-"
        lines.append(f"- {c.path} [tags: {tags}] — {c.description}")
    return "\n".join(lines) + "\n\n"


def _words(text: str) -> set[str]:
    return {w for w in _WORD.findall(text.lower()) if len(w) > 2 and w not in _STOPWORDS}


def _tag_in_text(tag: str, lowered_text: str) -> bool:
    for form in {tag, tag.replace("-", " ")}:
        if re.search(r"\b" + re.escape(form) + r"s?\b", lowered_text):
            return True
    return False


def _first_line(body: str) -> str:
    """The first line of prose; a heading only when the body has nothing else
    (a note's heading usually just repeats its title)."""
    lines = [line.strip() for line in body.splitlines() if line.strip()]
    prose = next((line for line in lines if not line.startswith("#")), None)
    first = prose if prose is not None else (lines[0].lstrip("#").strip() if lines else "")
    return first[:SUMMARY_MAX_CHARS]


__all__ = ["Candidate", "rank_notes", "render_shortlist"]
