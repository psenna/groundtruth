# Scale benchmark — findings log

What each run measured and what it taught. **Read this before proposing another change to the survey or its budget,** so the same experiment is not run twice. Add a row and a lesson after every run.

Model for every run: qwen4 (one slot, 262k context, `reasoning_effort: none`), `max_tool_calls: 50`.

## Runs

| run | change under test | docs ok | lost to survey budget | queries | real dup pairs | notes |
|---|---|---|---|---|---|---|
| r1 | baseline | — | — | 44/56 | — | many `update_shrink` / organize-exhausted failures |
| r2 | #179–#184 (organize retries, wait for an unavailable LLM) | 100 | 20 | 52/56 | 1 (not read) | 0 `update_shrink`, 0 organize-exhausted |
| r3 | note `summary` + shortlist `shadow` (#186, #187) | 101 | 19 | 53/56 | 0 | shortlist recall 100/97/95/87% per wave; no job had its main note outside |
| r4c | shortlist `on` | 108 | 12 | 49/56 | 1 | tool calls and tokens unchanged vs r3; the one real dup was two notes created by **one** job in an empty vault |
| r5 | survey stop rule + `(N tool calls left)` + narrowed-repeat hint (#191) | 102 | 15 | 50/56 | 0 | all three ignored by the model |
| r6 | survey grep has no `path` (#193) | 114 | **6** | 52/56 | 0 | 0 path-scoped greps; the 6 failures are all the grep-every-detail pattern |
| r7 | organize and reduce keep "X supersedes ADR-N" (§7.5, #201) | 112 | 8 | **56/56** | 0 | both ADR-replacement queries pass for the first time; C queries 12/12 |
| r8 | repeat of r7 (same code) | 110 | 10 | 52/56 | 0 | S 6/6 again; first C leak since #166 (search refresh "from 5 minutes to 1 minute"); 2 recovery `budget_exhausted` refusals |

## Lessons

1. **Run-to-run noise is large.**
   - The documents lost to the survey budget are almost a different set every run: r3 and r4c shared 2 of their 31 failures.
   - The query score moves with *which* documents were lost. For example, INC-105, the pentest and the 2.8 changelog were lost in r4c only, and their queries failed.
   - So a 3–4 document or 3–4 query difference between two single runs is noise. Do not conclude from one run per variant.
2. **Survey budget exhaustion is the main cause of lost documents and failed queries.** Every exhaustion is at `max_tool_calls`. The other failure causes were fixed by r2.
3. **What exhausts the budget** (LLM logs of the r4c and r5 failures):
   - The survey finds the right notes within the first few calls, then keeps going. It does two things:
     - **(a)** re-runs a vault-wide grep per folder and per file, which takes about half the budget in most failed jobs;
     - **(b)** greps every fact, number or name in the text.
   - Neither has a natural end, so **raising `max_tool_calls` only delays the failure.**
4. **Prompt rules do not change this model's search behaviour.**
   - r5 tried a stop-when-found rule, a remaining-call counter and a hint on narrowed repeats. All were ignored; one job got the hint 26 times.
   - Fixes have to be enforced by the tools (r6: no `path` on the survey's grep), not asked for in the prompt.
   - r6 confirmed it: with no `path` on the survey's grep, the per-folder and per-file sweep disappeared, and budget losses fell from 12–20 per run to 6, with 0 duplicates and 52/56 queries.
5. **The shortlist** (`survey_shortlist`, §7.4):
   - It ranks well: 85–100% of the notes the survey named were in the top 30.
   - It hid no main note, so it carries no duplicate risk.
   - But showing it (`on`) did **not** reduce the survey's tool calls or tokens.
   - The default stays `shadow`. Recall falls as the vault grows (87% at ~87 notes), so a larger vault needs a larger `survey_shortlist_size`.
6. **Read flagged duplicate pairs before counting them.**
   - The checker flags same-title notes, such as `apis/X` and `services/X`, or meetings with the same title on different dates, even when they share about 5% of their text.
   - Only pairs with real text overlap are duplicates. Report "real dup pairs", not the raw count.
7. **One real duplicate came from organize, not the survey.** A single job, in an empty vault, created `product/Cancellation policy.md` and `product/Booking cancellation policy.md`. Nothing yet checks near-identical titles within one ingest.
8. **Operations:**
   - **`on`/`off` config values break when set through the Helm chart.** `toYaml` writes `"on"` unquoted and PyYAML reads it as `true`; #190 fixed `survey_shortlist`, and any new on/off-style string setting needs the same tolerance.
   - **Releases are tag-driven.** Confirm the pod runs the new tag before benchmarking; one r4 attempt ran on the old image.
   - **Stopping a driver script can leave its `docker run` children submitting waves.** Kill the containers too.
   - **Vaults ingest in parallel, one job each,** and with a one-slot LLM that only slows every job down.
9. **What is left after r6:**
   - All 6 remaining budget failures are pattern (b), grepping every fact of the text. In `engineering-handbook-index`, 48 greps covered every term in the index: `freeze`, `rollback`, `channel`, `dashboards`, and so on.
   - `incident-105` failed in both r4c and r6. In r6 the model degenerated into a 5,589-character alternation and sent it 10 times; every attempt was refused as too long and still charged.
10. **The ADR-replacement queries failed because of ingestion, not recovery** (r4c–r6).
    - Organize merged the superseding ADR into the old ADR's note, and the conflict rule ("do not write that a value supersedes something earlier") erased the relation. In r6 no note mentioned ADR-004 or ADR-007.
    - §7.5 now says a named supersession is a relation, not a contradiction (#200), and both prompts keep it (#202). In r7 both queries passed and the C queries stayed at 12/12.
    - The vault is not yet clean. `ADR-004 Sendwave as the Email Provider` now holds the Postline decision with "Superseded by ADR-010" and the old title. `ADR-007 Pricing Cache TTL` kept its old 60-second value next to a "Superseded by" link, so an old value survives in a note. No query caught either, but watch the C queries in the next runs.
    - The budget losses were 8, against 6 in r6: within the noise of lesson 1.
11. **r8 repeated r7 on the same code.**
    - The ADR-replacement queries passed again (S 6/6), so the §7.5 fix holds across two runs.
    - **First leaked old value since #166.** `services/Search.md` said "shortened the refresh interval from 5 minutes to 1 minute". Reduce had kept the current value only, plus the item "The Discovery team shortened the search index refresh interval". Organize then put that verb next to the old value it found in the note it was updating, which brought the old value back. The same note in r6 and r7 had no comparison.
      - So an item that only says a value changed ("shortened", "raised", "replaced") invites organize to restate the old value from the existing note.
      - It is not yet known whether #202's exception made organize more willing to do this. It is one case in 24 C answers over two runs.
    - Two queries were refused with `budget_exhausted` in *recovery* (ADR-006 owner, the Sendwave→Postline release). This did not happen in r6 or r7. Check the recovery logs before counting it as noise.
    - INC-105's root cause failed again, as in r4c and r6.
