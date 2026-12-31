# Scale benchmark — a project-sized body of information

`benchmark/development` ingests 17 documents. This benchmark ingests **120** (about 360 KB) into one vault, in four cumulative waves of 30, and scores the result mostly by script. It asks what the small benchmark cannot:

| question | how it is measured |
|---|---|
| Does survey cost stay bounded as the vault grows? | per wave: survey tokens average and max against the vault size at ingest |
| Do ingests keep succeeding at volume? | jobs succeeded / failed per wave |
| Does the vault stay one-note-per-topic? | notes per document, note sizes, likely-duplicate pairs (similar title or overlapping text), thin notes |
| Do later documents replace earlier values? | 12 values change in a later wave; the answer must carry the new value and not the old one |
| Does a verbatim re-ingest dedup? | 4 re-ingests in wave 4 |
| Are answers correct and grounded? | 68 queries scored by regex (`must:` / `not:`); out-of-scope questions must be refused |
| Does it stay navigable? | undeclared folders, dangling links, orphans, tag spread |

Results and lessons from every run so far are in [`FINDINGS.md`](FINDINGS.md): read it before changing the survey or its budget.

## Layout

- `facts.md` — the fact sheet every document agrees with, including the table of 12 values that change.
- `docs.json` — manifest: id, wave, file, kind, size class, brief and the anchor facts of each document.
- `corpus/wave-1..4/` — the documents. Wave 4 also holds 4 near-duplicate restatements; the 4 verbatim re-ingests are not stored twice, `run.mjs` re-sends the original.
- `schema.md` — 8 flat folders. `queries.md` — queries with their expected answers.
- `scripts/verify-corpus.mjs` — offline check of the corpus (no server).
- `scripts/run.mjs`, `scripts/check.mjs` — run and score against a groundtruth instance.

## Waves

| wave | adds | changes |
|---|---|---|
| 1 | 8 service overviews, glossary, onboarding, team and security policy, 5 ADRs, 4 runbooks | first values of C1, C2, C4, C6, C7, C8, C11, C12 |
| 2 | 8 runbooks, 8 API references, 4 ADRs, 6 meetings, 4 postmortems | first values of C3, C5, C9, C10 |
| 3 | 6 release notes, 4 ADRs, 4 postmortems, product documents, 6 meetings, leadership and SLO change, 2 runbooks | C1, C2, C4, C6, C8, C10 |
| 4 | 6 change documents, 4 verbatim re-ingests, 4 near-duplicates, 4 postmortems, 4 runbooks, API changelogs, meetings, security | C3, C5, C7, C9, C11, C12 |

## Running it

```bash
GT=http://<host>:<port>; V=scale-<model>-r1
node scripts/verify-corpus.mjs                 # once, offline
node scripts/run.mjs create $GT $V
node scripts/run.mjs schema $GT $V
for W in 1 2 3 4; do
  node scripts/run.mjs ingest $GT $V $W
  node scripts/run.mjs wait   $GT $V
  node scripts/check.mjs --target $GT --vault $V --wave $W --json wave$W.json
done
node scripts/run.mjs jobs $GT $V               # per-job tokens
```

Check after every wave, not only at the end: the queries active at wave W are the ones whose range contains W (a changed value is asked twice, old value before its wave and new value after).

## Reading the report

- **`ingest`** line per wave: documents of that wave (the outcome of each document's last attempt), failures, dedup hits, resubmissions, notes created/updated, and the vault size at the start and end of the wave. Jobs are assigned to a wave by `source_label` (`wave<N>/<file>`, set by `run.mjs`); a server that does not return the label is matched by `source_sha` against the corpus.
- **`survey`** line per wave: tokens, model turns, tool calls and seconds per job, averaged over that wave's jobs whose survey ran (a job that failed before its first LLM call is not a sample), plus how many jobs exhausted the survey budget. Turns and tool calls need a server that records `agent_runs` on the job; otherwise they show `–`. A flat curve across waves means survey cost does not depend on vault size; a rising one is the scaling limit. Tokens overstate cost on a server with prefix caching; the seconds column does not.
- **`shortlist`** line per wave (server with `survey_shortlist` `shadow` or `on`, §7.4): of the notes each successful survey named, how many sat inside the candidate shortlist, how many jobs had all of them inside, and the median rank. Every note that fell outside is listed (`outside: <doc> → <note>`): these are the notes a shortlist would have hidden, so inspect them before turning `on`.
- **`notes`**: `notes/doc` over documents actually ingested. Near 1 is healthy for this corpus; far above means fragmentation, far below means documents were folded together. `likely duplicates` lists note pairs to read by hand; pairs with similar titles and no shared text (e.g. `Q3 roadmap` / `Q4 roadmap`) are listed on their own line and not flagged.
- **`notes`** also counts notes carrying a one-line `summary` (§6); notes written before the summary existed gain one on their next update.
- **`queries`**: any failure is listed with why: `missing` (right kind, wrong content), `old value present` (a superseded value leaked), `refused` (over-refusal), `answered an out-of-scope question`. The JSON keeps the full answer text. `--skip-queries` reports ingest and notes only.
- Recovery is non-deterministic: rerun a failing query before concluding anything.

Faithfulness of note prose is still a human judgement; this benchmark does not replace the rubric in `benchmark/development`.
