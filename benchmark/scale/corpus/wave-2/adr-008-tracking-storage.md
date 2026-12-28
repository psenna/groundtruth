# ADR-008: TimescaleDB for tracking

## Status

Status accepted

## Context

The tracking service, owned by the Tracking team and written in Go, records position and status events for every container in transit. Events arrive continuously from carriers, ports and device feeds, and each one is a small time-stamped record. The main read patterns are "latest state of this shipment", "history of this shipment over a time range", and aggregate reports per carrier and lane.

The first prototype stored events in the same kind of relational tables used by other services. It worked at small volume, but table size and index maintenance became a problem as more carriers connected. Deleting old rows was also slow and caused bloat.

## Decision

Tracking events are stored in TimescaleDB. Events go into a hypertable partitioned by time, with the container reference as a secondary dimension for lookups.

The retention policy has two tiers:

- Raw data is retained for 90 days
- Hourly aggregates are kept for 5 years

Raw events older than the retention window are removed by dropping whole time chunks, which is fast and does not leave bloat. A continuous aggregate computes the hourly rollups from raw data as it arrives, so the aggregate remains available after raw rows are gone.

## Rationale

- Time partitioning matches the dominant query shape, since recent data is hot and old data is rarely touched.
- Chunk dropping makes retention cheap.
- Continuous aggregates let reporting use long ranges without scanning raw data.
- TimescaleDB is built on PostgreSQL, so the team keeps familiar SQL tooling, drivers and backup practice.

## Consequences

- Reports needing per-event detail older than the raw window cannot be produced; they can only use hourly aggregates.
- The team must monitor chunk sizes and compression settings as volume grows.
- Backups follow the platform schedule: a nightly full backup at 02:00 UTC, retained 35 days.
- Other services read tracking data through the service API, not directly from the database.

## Alternatives considered

Plain PostgreSQL with manual partitioning was rejected because of the operational effort of managing partitions by hand. A dedicated wide-column store was rejected because it would introduce a new technology to operate for a workload that fits a PostgreSQL extension.

## Operations

Chunk interval, compression and the retention job are configured in the `harbor-tracking` repository, so every change is reviewed. Dashboards in Lighthouse show ingestion rate, chunk count and the age of the oldest raw chunk, and alert thresholds page through Pagerline. The Tracking team, led by Priya Nair, reviews storage growth each quarter.

## Migration

Existing events from the prototype tables were copied into the hypertable in time order, in batches, while new events were written to both stores for a short overlap. Row counts per day and per carrier were compared before the old tables were retired. The migration needed no downtime, and the read API switched over with a feature flag that the Tracking team could flip back during the overlap.

## Review

The decision will be reviewed if raw event volume grows enough that compression and chunk settings no longer keep storage within budget.
