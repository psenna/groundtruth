# ADR-009: OpenSearch for search

## Status

Status accepted

## Context

The search service, owned by the Discovery team and written in Python, lets customers find shipments, bookings, ports and carriers by free text and filters. It needs full-text matching, filtering and ranking that a relational database does not provide well. The service must meet 99.5% availability and a p95 latency of 400 ms.

## Decision

Search runs on OpenSearch with 3 data nodes. The three nodes spread across availability zones in the primary region, `eu-north`, so that losing one node does not take search down.

Data is loaded from the source services through Harbor Bus events and periodic reconciliation. The index is refreshed every 5 minutes, which is acceptable because search is for discovery; exact, current state is always read from the owning service.

## Rationale

Elasticsearch licensing was the reason not to use it. OpenSearch offers the same query model under a licence the company is comfortable with, and the client libraries are close enough that the team can reuse existing experience.

## Consequences

- A new booking may take up to the refresh interval to show up in search results.
- Index mappings are versioned in the `harbor-search` repository, and changes that need a reindex are done by building a new index and switching an alias.
- Capacity is reviewed each quarter against index size and query load.

## Operations

The Discovery team watches cluster health, heap pressure and query latency on a Lighthouse dashboard. Alerts page through Pagerline. Snapshots of the index are taken as part of the platform backup routine, although the index can also be rebuilt from the source services if needed, which is the real recovery path.
