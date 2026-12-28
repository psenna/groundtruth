#!/usr/bin/env node
// Run helper for the scale benchmark.
//
//   node run.mjs create <target> <vault>           create the vault
//   node run.mjs schema <target> <vault>           set the vault schema (MCP update_schema)
//   node run.mjs ingest <target> <vault> <wave>    submit every document of a wave (async)
//   node run.mjs wait   <target> <vault>           poll /jobs until the queue is drained
//   node run.mjs jobs   <target> <vault>           one line per job
//   node run.mjs dump   <target> <vault>           print every note
//
// <target> is a base URL. No npm deps. Waves are cumulative in one vault.

import { readFileSync, existsSync } from "node:fs";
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
const [cmd, rawTarget, vault, wave] = process.argv.slice(2);
const T = (rawTarget || "").replace(/\/$/, "");
if (!cmd || !T || !vault) {
  console.error("usage: node run.mjs <create|schema|ingest|wait|jobs|dump> <target> <vault> [wave]");
  process.exit(2);
}

async function api(path, opts) {
  const r = await request(T + path, opts);
  let body; try { body = JSON.parse(r.text); } catch { body = r.text; }
  return { status: r.status, body };
}
const jpost = (path, obj) => api(path, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(obj) });

async function mcp(method, params, sid) {
  const h = { "content-type": "application/json", accept: "application/json, text/event-stream" };
  if (sid) h["mcp-session-id"] = sid;
  const r = await request(T + "/mcp/", { method: "POST", headers: h, body: JSON.stringify({ jsonrpc: "2.0", id: Date.now(), method, params }) });
  const newSid = r.headers["mcp-session-id"];
  let body;
  if ((r.headers["content-type"] || "").includes("event-stream")) {
    const dl = r.text.split("\n").find((l) => l.startsWith("data:"));
    body = dl ? JSON.parse(dl.slice(5).trim()) : null;
  } else body = r.text ? JSON.parse(r.text) : null;
  return { sid: newSid, body };
}

if (cmd === "create") {
  const r = await jpost("/vaults", { name: vault, repo_root: `/data/${vault}`, init: true });
  console.log(r.status, JSON.stringify(r.body));
} else if (cmd === "schema") {
  const md = readFileSync(join(BENCH, "schema.md"), "utf8");
  const init = await mcp("initialize", { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "bench", version: "1" } });
  await mcp("notifications/initialized", {}, init.sid).catch(() => {});
  const r = await mcp("tools/call", { name: "update_schema", arguments: { vault, markdown: md, rationale: "scale benchmark: 8 flat folders" } }, init.sid);
  console.log(JSON.stringify(r.body?.result ?? r.body));
} else if (cmd === "ingest") {
  const docs = JSON.parse(readFileSync(join(BENCH, "docs.json"), "utf8")).filter((d) => d.wave === Number(wave));
  for (const d of docs) {
    // a verbatim re-ingest reads the file of the document it repeats
    const file = d.dup_of ? sourceOf(d.dup_of) : join(BENCH, "corpus", `wave-${d.wave}`, d.file);
    const text = readFileSync(file, "utf8");
    const r = await jpost("/ingest", { vault, text, source_label: `wave${d.wave}/${d.file}` });
    console.log(`${d.id} wave${d.wave}/${d.file} -> ${r.status} ${JSON.stringify(r.body)}`);
  }
} else if (cmd === "wait") {
  let last = "";
  for (;;) {
    const { body } = await api("/jobs?limit=500");
    const mine = (Array.isArray(body) ? body : []).filter((j) => j.vault === vault);
    const s = mine.reduce((m, j) => ((m[j.state] = (m[j.state] || 0) + 1), m), {});
    const cur = JSON.stringify(s);
    if (cur !== last) { console.log(new Date().toLocaleTimeString(), cur); last = cur; }
    if (!mine.some((j) => j.state === "queued" || j.state === "running")) break;
    await new Promise((z) => setTimeout(z, 20000));
  }
  console.log("queue drained");
} else if (cmd === "jobs") {
  const { body } = await api("/jobs?limit=500");
  const mine = (Array.isArray(body) ? body : []).filter((j) => j.vault === vault)
    .sort((a, b) => (a.started_at || "").localeCompare(b.started_at || ""));
  for (const j of mine) {
    const tu = Object.entries(j.token_usage || {}).map(([k, v]) => `${k}:${typeof v === "object" ? v.total_tokens : v}`).join(" ");
    console.log(j.state.padEnd(9), (j.source_label || "?").padEnd(46),
      `c:${j.notes_created?.length ?? 0} u:${j.notes_updated?.length ?? 0}`,
      j.deduplicated ? "DEDUP" : "", tu ? `| ${tu}` : "", j.error ? `| ${j.error.slice(0, 120)}` : "");
  }
} else if (cmd === "dump") {
  const { body: list } = await api(`/notes?vault=${encodeURIComponent(vault)}`);
  const notes = Array.isArray(list) ? list : [];
  console.log(`# ${vault} — ${notes.length} notes\n`);
  for (const n of notes) {
    const { body } = await api(`/notes/${encodeURIComponent(vault)}/${encodeURIComponent(n.path)}`);
    console.log("=".repeat(78));
    console.log(`PATH: ${n.path}`);
    console.log(`TAGS: ${JSON.stringify(n.tags)}`);
    console.log("-".repeat(78));
    console.log((body?.body ?? body?.content ?? JSON.stringify(body)).trim());
    console.log();
  }
} else {
  console.error("unknown command:", cmd);
  process.exit(2);
}

function sourceOf(file) {
  for (const w of [1, 2, 3, 4]) {
    const p = join(BENCH, "corpus", `wave-${w}`, file);
    if (existsSync(p)) return p;
  }
  throw new Error(`no corpus file ${file}`);
}
