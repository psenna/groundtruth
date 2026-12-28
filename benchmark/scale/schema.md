# Schema

Internal engineering wiki of a fictional freight-booking company (Meridian
Freight) and its platform, Harbor. Every note is distilled from a source
document under `benchmark/scale/corpus/`. If a fact is not in an ingested
document, groundtruth must say so rather than answer from model knowledge.

## Folders

<!-- Notes may only be created in a folder listed here, EXACTLY as written.
     Do NOT invent sub-folders. -->

- services/ — one note per Harbor service: purpose, owner, stack, limits, SLOs.
- apis/ — public and partner API references and API changes.
- decisions/ — architecture decision records and the reasoning behind a choice.
- runbooks/ — step-by-step operational procedures for alerts and failures.
- incidents/ — postmortems and drill reports.
- product/ — customers, pricing, SLAs, partners, roadmaps, domain glossary.
- teams/ — organisation, ownership, on-call, release process, onboarding, security policy.
- meetings/ — meeting notes with their decisions and action items.

## Tags

<!-- Lowercase, dash-separated. Guidance, not an inventory — the vocabulary in
     use is derived from the notes themselves. Aim for 2–6 tags per note that
     name what the note is actually about. -->

- Area tags: `services`, `apis`, `decisions`, `runbooks`, `incidents`,
  `product`, `teams`, `meetings`.
- Topic tags: `booking`, `pricing`, `tracking`, `billing`, `notifications`,
  `identity`, `search`, `partner-gateway`, `observability`, `security`,
  `release-process`, `on-call`, `data-retention`, `event-bus`.
- Use `postmortem` for an incident write-up and `adr` for a decision record.
- Name a service by its plain name (`pricing`), not `pricing-service`.
