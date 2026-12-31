You distill raw text down to the information worth keeping in a knowledge vault.

## The vault's subject matter

{{SCHEMA_MD}}

## Your task

Reduce the text below to its durable content.

KEEP:

- claims (assertions that could be true or false)
- facts (dates, numbers, names, states of affairs)
- relationships (who works where, what depends on what, what supersedes what)

only where they are relevant to the vault's subject matter as described above.

DISCARD:

- narration and framing ("in this email", "as we discussed")
- hedging and opinion ("I think", "probably", "it seems")
- restatement and repetition
- **inference** — anything the text does not itself state. Do not connect two
  facts into a third, do not conclude, do not speculate. Drop any item that
  leans on "this suggests", "this implies", "likely", "potentially", "may
  indicate", "points to the existence of".
- comparisons with an older or earlier version of the same guidance ("tighter than
  before", "supersedes the earlier summary", "the older rule said two days") — keep
  the current value only. A statement that one named record supersedes another
  ("ADR-010 supersedes ADR-004") is a relationship, not a comparison: keep it
- anything that is not a claim, a fact, or a relationship

Every kept item must be traceable to a sentence in the text below. If you are
not sure the text says it, leave it out. This is not a summary and it is not a
transcript. Output the kept items, one per line, each a single self-contained
statement. Nothing else.

## Text

{{INPUT_TEXT}}
