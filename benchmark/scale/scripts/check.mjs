#!/usr/bin/env node
// Checks for a scale-benchmark vault after wave N.
//
//   node check.mjs --target <url> --vault <name> --wave N [--json out.json]
//
// Reports ingest results (success, dedup, tokens, survey cost against vault size),
// note structure (folders, thin notes, orphans, dangling links, likely duplicates)
// and query correctness scored by regex (queries.md). It never judges prose quality.

import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import http from "node:http";
import https from "node:https";

// node:http instead of fetch: fetch gives up after 300 s without response headers,
// and a recovery run that exhausts its budget can take longer than that.
function request(url, { method = "GET", headers = {}, body } = {}, capMs = 900000) {
  return new Promise((resolve, reject) => {
    const u = new URL(url);
    const req = (u.protocol === "https:" ? https : http).request(u, { method, headers }, (res) => {
      const chunks = [];
      res.on("data", (c) => chunks.push(c));
      res.on("end", () => resolve({ status: res.statusCode, headers: res.headers, text: Buffer.concat(chunks).toString("utf8") }));
    });
    req.setTimeout(capMs, () => req.destroy(Object.assign(new Error("request cap reached"), { code: "ETIMEDOUT" })));
    req.on("error", reject);
    if (body !== undefined) req.write(body);
    req.end();
  });
}

import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const BENCH = join(HERE, "..");
const args = Object.fromEntries(process.argv.slice(2).reduce((acc, a, i, arr) => {
  if (a.startsWith("--")) acc.push([a.slice(2), arr[i + 1] === undefined || arr[i + 1].startsWith("--") ? true : arr[i + 1]]);
  return acc;
}, []));
const TARGET = (args.target || process.env.GT || "").replace(/\/$/, "");
const VAULT = args.vault;
const WAVE = Number(args.wave);
if (!TARGET || !VAULT || !WAVE) {
  console.error("usage: node check.mjs --target <url> --vault <name> --wave N [--json out.json] [--skip-queries]");
  process.exit(2);
}

async function api(path, opts = {}) {
  const r = await request(TARGET + path, opts);
  let body; try { body = JSON.parse(r.text); } catch { body = r.text; }
  return { status: r.status, body };
}
async function pMap(items, fn, concurrency) {
  const out = new Array(items.length); let i = 0;
  await Promise.all(Array.from({ length: Math.min(concurrency, items.length) }, async () => {
    while (i < items.length) { const idx = i++; out[idx] = await fn(items[idx], idx); }
  }));
  return out;
}

const SCHEMA_MD = readFileSync(join(BENCH, "schema.md"), "utf8");
const FOLDERS = [...SCHEMA_MD.matchAll(/^- ([a-z][a-z0-9/-]*\/)\s+—/gm)].map((m) => m[1]);
const NORMALIZED_TAG = /^[a-z0-9]+(-[a-z0-9]+)*$/;
const PLACEHOLDER = /\b(placeholder|to-?do|tbd|tba|wip|fixme|stub|coming soon)\b/i;
const DECLINES = /(does not contain|doesn't contain|no information|not (?:in|covered|mentioned|stated|described)|cannot find|can't find|does not (?:say|state|specify|list|mention)|no (?:record|mention|evidence))/i;
const tokens = (n) => (typeof n === "object" ? n.total_tokens || 0 : n || 0);
const sum = (a) => a.reduce((x, y) => x + y, 0);
const result = { target: TARGET, vault: VAULT, wave: WAVE, when: new Date().toISOString(), flags: [] };
const flag = (m) => result.flags.push(m);

// --- 1. ingest jobs ---------------------------------------------------------------
// A job is assigned to a wave by its source_label ("wave<N>/<file>"); a server that
// does not return the label falls back to matching source_sha against the corpus.
const DOCS = JSON.parse(readFileSync(join(BENCH, "docs.json"), "utf8"));
const docBySha = {};
for (const d of DOCS) {
  // dup_of names the file of the document a verbatim re-ingest repeats
  const orig = d.dup_of ? DOCS.find((x) => x.file === d.dup_of && !x.dup_of) : d;
  if (!orig) continue;
  const { file, wave } = orig;
  let text; try { text = readFileSync(join(BENCH, "corpus", `wave-${wave}`, file), "utf8"); } catch { continue; }
  const sha = createHash("sha256").update(text).digest("hex");
  (docBySha[sha] ||= []).push(d);
}
const jobDoc = (j) => {
  const m = (j.source_label || "").match(/^wave(\d)\/(.+)$/);
  if (m) return { wave: Number(m[1]), key: j.source_label };
  const ds = docBySha[j.source_sha] || [];
  // a verbatim re-ingest shares its original's hash: a dedup hit is the later one
  const d = j.deduplicated ? ds[ds.length - 1] : ds[0];
  return d ? { wave: d.wave, key: `wave${d.wave}/${d.file}` } : { wave: 0, key: j.source_sha || j.id };
};
const { body: jobsBody } = await api("/jobs?limit=500");
const jobs = (Array.isArray(jobsBody) ? jobsBody : []).filter((j) => j.vault === VAULT)
  .sort((a, b) => (a.started_at || "").localeCompare(b.started_at || ""));
const stats = (xs) => xs.length ? { avg: Math.round(sum(xs) / xs.length), max: Math.max(...xs), n: xs.length } : { avg: null, max: null, n: 0 };
const fmt = (v) => (v === null || v === undefined ? "–" : v);
{
  let notesSoFar = 0;
  const byWave = {};
  const lastByDoc = {};
  for (const j of jobs) {
    const { wave: w, key } = jobDoc(j);
    j._wave = w; j._doc = key;
    const b = (byWave[w] ||= { jobs: 0, created: 0, updated: 0, survey: [], turns: [], calls: [], retrieval_s: [], organize: [], seconds: 0, start: notesSoFar, exhausted: 0, sl: { size: null, jobs: 0, named: 0, inside: 0, jobs_all_inside: 0, ranks: [], outside: [] } });
    b.jobs++;
    b.created += j.notes_created?.length || 0;
    b.updated += j.notes_updated?.length || 0;
    // only jobs whose survey actually ran: a job that failed before its first LLM call is not a cost sample
    const st = tokens(j.token_usage?.survey);
    if (st > 0) {
      b.survey.push(st);
      b.organize.push(tokens(j.token_usage?.organize));
      if (j.stage_timings?.retrieval !== undefined) b.retrieval_s.push(j.stage_timings.retrieval);
      const run = j.agent_runs?.survey;
      if (run) { b.turns.push(run.turns); b.calls.push(run.tool_calls); }
    }
    if (j.agent_runs?.survey?.tripped_limit || /budget exhausted/.test(j.error || "")) b.exhausted++;
    // §7.4 shadow/on shortlist: where the notes the survey named sat in the ranking
    if (j.shortlist_size && j.state === "succeeded") {
      const ranks = Object.entries(j.shortlist_ranks || {});
      b.sl.size = j.shortlist_size; b.sl.jobs++;
      b.sl.named += ranks.length;
      const inside = ranks.filter(([, r]) => r !== null);
      b.sl.inside += inside.length;
      if (inside.length === ranks.length) b.sl.jobs_all_inside++;
      b.sl.ranks.push(...inside.map(([, r]) => r));
      for (const [p, r] of ranks) if (r === null) b.sl.outside.push({ source: key, note: p });
    }
    b.seconds += sum(Object.values(j.stage_timings || {}));
    notesSoFar += j.notes_created?.length || 0;
    b.end = notesSoFar;
    lastByDoc[key] = j;
  }
  // per document, the outcome of its last attempt
  const docs = Object.values(lastByDoc);
  result.ingest = Object.fromEntries(Object.entries(byWave).map(([w, b]) => {
    const mine = docs.filter((j) => j._wave === Number(w));
    const sv = stats(b.survey), tu = stats(b.turns), tc = stats(b.calls), rs = stats(b.retrieval_s.map((x) => Math.round(x)));
    return [w, {
      jobs: b.jobs, documents: mine.length, resubmissions: b.jobs - mine.length,
      succeeded: mine.filter((j) => j.state === "succeeded").length, failed: mine.filter((j) => j.state === "failed").length,
      deduplicated: mine.filter((j) => j.deduplicated).length, survey_budget_exhausted: b.exhausted,
      notes_created: b.created, notes_updated: b.updated,
      survey_tokens_avg: sv.avg, survey_tokens_max: sv.max, survey_samples: sv.n,
      survey_turns_avg: tu.avg, survey_turns_max: tu.max, survey_tool_calls_avg: tc.avg, survey_tool_calls_max: tc.max,
      survey_seconds_avg: rs.avg, survey_seconds_max: rs.max,
      organize_tokens_avg: stats(b.organize).avg,
      shortlist: b.sl.jobs ? { size: b.sl.size, jobs: b.sl.jobs, named: b.sl.named, inside: b.sl.inside, jobs_all_inside: b.sl.jobs_all_inside, median_rank: b.sl.ranks.length ? [...b.sl.ranks].sort((x, y) => x - y)[Math.floor(b.sl.ranks.length / 2)] : null, outside: b.sl.outside } : null,
      vault_notes_at_start: b.start, vault_notes_at_end: b.end, seconds: Math.round(b.seconds),
    }];
  }));
  result.documents_ingested = docs.filter((j) => j.state === "succeeded" && !j.deduplicated && j._wave <= WAVE).length;
  result.failures = docs.filter((j) => j.state === "failed").map((j) => ({ source: j._doc, stage: j.failure_stage, error: (j.error || "").slice(0, 160) }));
  result.tokens = {};
  for (const j of jobs) for (const [k, v] of Object.entries(j.token_usage || {})) result.tokens[k] = (result.tokens[k] || 0) + tokens(v);
  if (jobs.some((j) => j.state === "queued" || j.state === "running")) flag("ingest still in progress");
  if (result.failures.length) flag(`${result.failures.length} document(s) not ingested`);
}

// --- 2. notes ---------------------------------------------------------------------
const { body: noteList } = await api(`/notes?vault=${encodeURIComponent(VAULT)}`);
const notes = Array.isArray(noteList) ? noteList : [];
const bodies = {};
const summaries = {};
await pMap(notes, async (n) => {
  const { body } = await api(`/notes/${encodeURIComponent(VAULT)}/${encodeURIComponent(n.path)}`);
  bodies[n.path] = body?.body ?? body?.content ?? "";
  if (body?.frontmatter?.summary) summaries[n.path] = body.frontmatter.summary;
}, 6);
const docsSoFar = result.documents_ingested;
const folderCount = {};
const undeclared = [], badTags = [], thin = [];
for (const n of notes) {
  const folder = n.path.includes("/") ? n.path.slice(0, n.path.lastIndexOf("/") + 1) : "";
  folderCount[folder || "(root)"] = (folderCount[folder || "(root)"] || 0) + 1;
  if (!FOLDERS.includes(folder)) undeclared.push(n.path);
  const t = n.tags || [];
  if (t.length < 2 || t.length > 6 || t.some((x) => !NORMALIZED_TAG.test(x))) badTags.push(n.path);
  const b = (bodies[n.path] || "").trim();
  if (b.length < 400 || PLACEHOLDER.test(b)) thin.push(n.path);
}
const tagUse = {};
for (const n of notes) for (const t of n.tags || []) tagUse[t] = (tagUse[t] || 0) + 1;

// links
const WIKILINK = /\[\[([^[\]|#]+)(?:#[^[\]|]*)?(?:\|[^[\]]*)?\]\]/g;
const keys = new Set();
for (const n of notes) { const s = n.path.replace(/\.md$/, ""); keys.add(s); keys.add(s.split("/").pop()); }
const dangling = [], inDeg = {}, outDeg = {};
for (const n of notes) {
  const ls = [...(bodies[n.path] || "").matchAll(WIKILINK)].map((m) => m[1].trim());
  outDeg[n.path] = ls.length;
  for (const l of ls) {
    if (!keys.has(l)) { dangling.push([n.path, l]); continue; }
    for (const t of notes) { const s = t.path.replace(/\.md$/, ""); if (s === l || s.split("/").pop() === l) inDeg[t.path] = (inDeg[t.path] || 0) + 1; }
  }
}
const orphans = notes.filter((n) => !outDeg[n.path] && !inDeg[n.path]).map((n) => n.path);

// likely duplicates: similar titles or heavily overlapping text
const words = (s) => new Set(s.toLowerCase().replace(/\.md$/, "").split(/[^a-z0-9]+/).filter((w) => w.length > 2));
const shingles = (s) => { const w = s.toLowerCase().split(/\W+/).filter(Boolean); const out = new Set(); for (let i = 0; i + 4 <= w.length; i++) out.add(w.slice(i, i + 4).join(" ")); return out; };
const jac = (a, b) => { if (!a.size || !b.size) return 0; let i = 0; for (const x of a) if (b.has(x)) i++; return i / (a.size + b.size - i); };
const titleW = Object.fromEntries(notes.map((n) => [n.path, words(n.path.split("/").pop())]));
const sh = Object.fromEntries(notes.map((n) => [n.path, shingles(bodies[n.path] || "")]));
const dupPairs = [];
for (let i = 0; i < notes.length; i++) for (let j = i + 1; j < notes.length; j++) {
  const a = notes[i].path, b = notes[j].path;
  const tj = jac(titleW[a], titleW[b]), bj = jac(sh[a], sh[b]);
  if (tj >= 0.6 || bj >= 0.3) dupPairs.push({ a, b, title_similarity: Number(tj.toFixed(2)), text_overlap: Number(bj.toFixed(2)) });
}
// similar titles with no shared text (e.g. "Q3 roadmap" / "Q4 roadmap") are listed, not flagged
const isSameTitleOnly = (p) => p.text_overlap < 0.05 && p.title_similarity >= 0.6;
const likelyDups = dupPairs.filter((p) => !isSameTitleOnly(p));
const sameTitleOnly = dupPairs.filter(isSameTitleOnly);
const sizes = notes.map((n) => (bodies[n.path] || "").length).sort((a, b) => a - b);
result.notes = {
  with_summary: Object.keys(summaries).length,
  count: notes.length, documents_ingested: docsSoFar, notes_per_document: Number((notes.length / Math.max(1, docsSoFar)).toFixed(2)),
  by_folder: folderCount, undeclared_folder: undeclared, bad_tags: badTags, thin_under_400_chars: thin,
  size_chars: { min: sizes[0] ?? 0, median: sizes[Math.floor(sizes.length / 2)] ?? 0, max: sizes[sizes.length - 1] ?? 0 },
  distinct_tags: Object.keys(tagUse).length, tags_used_once: Object.entries(tagUse).filter(([, c]) => c === 1).length,
  dangling, orphans, likely_duplicates: likelyDups, similar_titles_no_shared_text: sameTitleOnly,
};
if (undeclared.length) flag(`${undeclared.length} note(s) in an undeclared folder`);
if (dangling.length) flag(`${dangling.length} dangling wikilink(s)`);
if (thin.length) flag(`${thin.length} note(s) under 400 characters`);
if (likelyDups.length) flag(`${likelyDups.length} likely duplicate pair(s)`);

// --- 3. queries ---------------------------------------------------------------------
const qraw = readFileSync(join(BENCH, "queries.md"), "utf8");
const queries = [...qraw.matchAll(/^- \[([GSCR])\]\s+(\d)(?:-(\d))?\s*\|\|\s*(.+?)\s*\|\|\s*(.+)$/gm)].map((m) => {
  const rest = m[5];
  const must = (rest.match(/must:\s*(.+?)(?:\s*\|\|\s*not:|$)/)?.[1] || "").split(/\s*;;\s*/).filter(Boolean);
  const not = rest.match(/not:\s*(.+)$/)?.[1];
  return { kind: m[1], from: Number(m[2]), to: m[3] ? Number(m[3]) : 9, q: m[4], must, not };
}).filter((q) => q.from <= WAVE && WAVE <= q.to && !args["skip-queries"]);
const rows = await pMap(queries, async (item) => {
  let body;
  try {
    ({ body } = await api("/query", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ vault: VAULT, question: item.q }) }));
  } catch (e) {
    return { kind: item.kind, q: item.q, ok: false, why: `request failed: ${e.code || e.name}`, outcome: "error", cited: [], answer: "" };
  }
  const outcome = body?.outcome || (body?.citations !== undefined ? "answer" : "refused");
  const text = body?.text || body?.message || "";
  const answered = outcome === "answer" && !(item.kind === "R" && DECLINES.test(text));
  let ok, why = "";
  if (item.kind === "R") { ok = !answered; if (!ok) why = "answered an out-of-scope question"; }
  else if (!answered) { ok = false; why = outcome === "answer" ? "declined in text" : `refused (${body?.reason || "?"})`; }
  else {
    const missing = item.must.filter((p) => !new RegExp(p, "i").test(text));
    const leaked = item.not && new RegExp(item.not, "i").test(text);
    ok = !missing.length && !leaked;
    if (missing.length) why = `missing: ${missing.join(" ; ")}`;
    if (leaked) why += `${why ? " | " : ""}old value present`;
  }
  return { kind: item.kind, q: item.q, ok, why, outcome, cited: (body?.citations || []).map((c) => c.path), answer: text };
}, 3);
const byKind = {};
for (const r of rows) { const b = (byKind[r.kind] ||= { total: 0, ok: 0 }); b.total++; if (r.ok) b.ok++; }
result.queries = { by_kind: byKind, total: rows.length, passed: rows.filter((r) => r.ok).length, failures: rows.filter((r) => !r.ok), rows };
const leakedRows = rows.filter((r) => r.why.includes("old value"));
if (leakedRows.length) flag(`${leakedRows.length} answer(s) still carry a superseded value`);

// --- report -----------------------------------------------------------------------
const line = "─".repeat(78);
console.log(`${line}\nscale benchmark — vault ${VAULT} — after wave ${WAVE}\n${line}`);
for (const [w, b] of Object.entries(result.ingest)) {
  console.log(`wave ${w} ingest : ${b.succeeded}/${b.documents} docs ok, ${b.failed} failed, ${b.deduplicated} dedup, ${b.resubmissions} resubmitted | notes +${b.notes_created} ~${b.notes_updated} | vault ${b.vault_notes_at_start}→${b.vault_notes_at_end} notes | ${b.seconds}s`);
  if (b.shortlist) {
    const s = b.shortlist;
    console.log(`     shortlist : named notes in top ${s.size}: ${s.inside}/${s.named}${s.named ? ` (${Math.round(100 * s.inside / s.named)}%)` : ""} | jobs with all inside ${s.jobs_all_inside}/${s.jobs} | median rank ${fmt(s.median_rank)}`);
    for (const o of s.outside) console.log(`       outside: ${o.source} → ${o.note}`);
  }
  console.log(`        survey : tokens avg ${fmt(b.survey_tokens_avg)} max ${fmt(b.survey_tokens_max)} | turns avg ${fmt(b.survey_turns_avg)} max ${fmt(b.survey_turns_max)} | tool calls avg ${fmt(b.survey_tool_calls_avg)} max ${fmt(b.survey_tool_calls_max)} | ${fmt(b.survey_seconds_avg)}s avg ${fmt(b.survey_seconds_max)}s max | budget exhausted ${b.survey_budget_exhausted} (n=${b.survey_samples})`);
}
for (const f of result.failures) console.log(`  ✗ ${f.source} [${f.stage}] ${f.error}`);
console.log(`tokens      : ${Object.entries(result.tokens).map(([k, v]) => `${k} ${v}`).join("  ")}`);
const nn = result.notes;
console.log(`notes       : ${nn.count} from ${nn.documents_ingested} docs (${nn.notes_per_document}/doc) | size min/med/max ${nn.size_chars.min}/${nn.size_chars.median}/${nn.size_chars.max} | with summary ${nn.with_summary}/${nn.count}`);
console.log(`folders     : ${Object.entries(nn.by_folder).map(([k, v]) => `${k} ${v}`).join("  ")}`);
console.log(`structure   : undeclared ${nn.undeclared_folder.length} | bad-tags ${nn.bad_tags.length} | thin ${nn.thin_under_400_chars.length} | dangling ${nn.dangling.length} | orphans ${nn.orphans.length} | dup-pairs ${nn.likely_duplicates.length} | tags ${nn.distinct_tags} (${nn.tags_used_once} used once)`);
for (const p of nn.likely_duplicates.slice(0, 12)) console.log(`  ≈ ${p.a}  ~  ${p.b}  (title ${p.title_similarity}, text ${p.text_overlap})`);
if (nn.similar_titles_no_shared_text.length) console.log(`  (similar titles, no shared text — not flagged: ${nn.similar_titles_no_shared_text.map((p) => `${p.a} / ${p.b}`).join("; ")})`);
console.log(`queries     : ${result.queries.passed}/${result.queries.total} | ${Object.entries(byKind).map(([k, v]) => `${k} ${v.ok}/${v.total}`).join("  ")}`);
for (const r of result.queries.failures) console.log(`  ✗ [${r.kind}] ${r.q} — ${r.why}`);
if (result.flags.length) console.log(`flags       : ${result.flags.join(" | ")}`);
console.log(line);
if (args.json) { (await import("node:fs")).writeFileSync(args.json, JSON.stringify(result, null, 2)); console.log(`wrote ${args.json}`); }
