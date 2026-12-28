# The tracking service

The tracking service tells customers where their cargo is. It ingests position reports for vessels, matches them to bookings and serves the current and historical position of a shipment to the web application, the mobile application and partners.

## Ownership and technology

- The tracking service is owned by the Tracking team, led by Priya Nair.
- It is written in Go and stores data in TimescaleDB.
- It listens on port 8083.
- Its code lives in the `harbor-tracking` repository.

TimescaleDB suits the workload because nearly all data is a time series of positions that is written continuously and queried by time range.

## Service level objectives

- Availability SLO is 99.9%; p95 latency target is 200 ms.

Lighthouse has a "Tracking overview" board showing ingest lag, query latency and error rate. Burn-rate alerts page the Tracking on-call engineer through Pagerline.

## Data flow

Position data comes from carriers, who push reports through the partner gateway or whose systems we poll.

- Vessel positions arrive from carriers about every 60 seconds.

Each report contains a vessel identifier, a latitude and longitude, a speed and a timestamp. The service validates the report, discards obvious nonsense such as positions on land far from any port, and writes it to a hypertable. It then looks up which confirmed bookings are on that vessel and updates their last known position.

When a booking is confirmed, the booking service announces it on Harbor Bus and tracking starts watching for reports for that sailing. When a vessel reaches its destination port, tracking publishes an arrival event that other services can use.

### Retention

- Raw position data is kept for 90 days.

After that period the raw rows are dropped by a scheduled policy. A downsampled summary of each voyage is kept longer so that historic journey maps still work.

## Dependencies

| Dependency | Use |
|---|---|
| TimescaleDB | Position storage and time-range queries |
| booking | Source of confirmed bookings via Harbor Bus |
| partner-gateway | Entry point for carrier position pushes |
| notifications | Sends arrival and delay messages to customers |

## Deployment

The service is built in Assembly and deployed to `eu-north` (primary) and `eu-west` (standby) through the release train, every second Thursday. Database credentials are read from Vaultline.

## Operating notes

- Rising ingest lag usually means a carrier has started sending a burst of backlog; check the per-carrier rate panel.
- Query latency problems are normally traced to missing chunk exclusion, meaning a query lacked a time bound.
- Nightly full backups run at 02:00 UTC and are retained for 35 days.
- Incidents are classed as SEV1 (customer-facing outage), SEV2 (degraded) or SEV3 (minor).

Pull requests to `harbor-tracking` need one approval.

## Queries

The most common query is "latest position for this booking", answered from a cached last-known-position value. The second is "route so far", a time-range query over the hypertable that returns points at a thinned resolution for map display, since a full-resolution route for a long voyage has far more points than a screen can show. Partners can request the same data through the partner gateway with the same limits.

## Data quality

Carriers sometimes send late, duplicate or out-of-order reports. The service keeps the report with the latest timestamp as the current position and stores all valid reports in order of their timestamps. Duplicate reports are ignored using the vessel and timestamp pair.
