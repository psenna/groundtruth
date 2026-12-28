#!/usr/bin/env node
// Offline check of the scale corpus; no server needed.
//
//   node verify-corpus.mjs
//
// - every manifest document exists (verbatim re-ingests are copied at run time);
// - sizes fit their class (s / m / l);
// - the concrete values of each document's anchors (numbers, `commands`, names, ids)
//   occur in the document;
// - every `must:` regex of every query occurs in the corpus up to each wave the
//   query is active in, and every `absent:` regex of an out-of-scope query occurs nowhere;
// - nothing in the corpus looks like a secret (long unbroken random-looking tokens).
// Exits 1 on any failure.

import { existsSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const BENCH = join(dirname(fileURLToPath(import.meta.url)), "..");
const docs = JSON.parse(readFileSync(join(BENCH, "docs.json"), "utf8"));
const RANGE = { s: [1200, 3400], m: [2000, 6200], l: [7000, 14000] };
const errors = [], warnings = [];
const err = (m) => errors.push(m);

const text = {};
for (const d of docs) {
  if (d.dup_of) continue;
  const p = join(BENCH, "corpus", `wave-${d.wave}`, d.file);
  if (!existsSync(p)) { err(`${d.id}: missing ${d.file}`); continue; }
  const t = readFileSync(p, "utf8");
  text[d.id] = t;
  const [lo, hi] = RANGE[d.size];
  if (t.length < lo || t.length > hi) warnings.push(`${d.id} ${d.file}: ${t.length} chars outside ${d.size} range ${lo}-${hi}`);
  if (!t.startsWith("# ")) err(`${d.id}: does not start with a # title`);
  for (const a of d.anchors) {
    const values = [
      ...a.matchAll(/`[^`]+`/g), ...a.matchAll(/\b[A-Z]{2,}-\d+\b/g), ...a.matchAll(/\b\d[\d.,:%]*\b/g),
      ...a.matchAll(/\b[A-Z][a-z]+ [A-Z][a-z]+\b/g),
    ].map((m) => m[0].replace(/`/g, ""));
    const flat = t.replace(/\s+/g, " ");
    const missing = values.filter((v) => !flat.includes(v));
    if (missing.length) err(`${d.id} ${d.file}: anchor "${a}" — missing ${JSON.stringify(missing)}`);
  }
  if (/[A-Za-z0-9+/_=-]{32,}/.test(t.replace(/https?:\/\/\S+/g, "")) || /\b[0-9a-f]{24,}\b/.test(t)) err(`${d.id}: long random-looking token`);
}
for (const d of docs) if (d.dup_of && !existsSync(join(BENCH, "corpus", `wave-${docs.find((x) => x.file === d.dup_of).wave}`, d.dup_of))) err(`${d.id}: dup_of ${d.dup_of} missing`);

const upTo = (w) => docs.filter((d) => d.wave <= w && text[d.id]).map((d) => text[d.id]).join("\n").replace(/\s+/g, " ");
const qraw = readFileSync(join(BENCH, "queries.md"), "utf8");
let n = 0;
for (const m of qraw.matchAll(/^- \[([GSCR])\]\s+(\d)(?:-(\d))?\s*\|\|\s*(.+?)\s*\|\|\s*(.+)$/gm)) {
  n++;
  const [, kind, from, to, q, rest] = m;
  if (kind === "R") {
    const absent = rest.match(/absent:\s*(.+)$/)?.[1];
    if (!absent) { err(`R query without absent: ${q}`); continue; }
    if (new RegExp(absent, "i").test(upTo(4))) err(`R query "${q}": /${absent}/ occurs in the corpus`);
    continue;
  }
  const must = (rest.match(/must:\s*(.+?)(?:\s*\|\|\s*not:|$)/)?.[1] || "").split(/\s*;;\s*/).filter(Boolean);
  if (!must.length) err(`query without must: ${q}`);
  for (let w = Number(from); w <= (to ? Number(to) : 4); w++) {
    const corpus = upTo(w);
    for (const p of must) if (!new RegExp(p, "i").test(corpus)) err(`query "${q}" (wave ${w}): /${p}/ not in the corpus`);
  }
}
console.log(`${docs.length} documents (${Object.keys(text).length} written, ${docs.filter((d) => d.dup_of).length} verbatim re-ingests), ${n} queries`);
console.log(`total corpus ${Object.values(text).reduce((a, t) => a + t.length, 0)} chars`);
for (const w of warnings) console.log(`warn: ${w}`);
for (const e of errors) console.log(`FAIL: ${e}`);
process.exit(errors.length ? 1 : 0);
