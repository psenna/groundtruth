# ADR-007: Pricing cache TTL

## Status

Status accepted

## Context

The pricing service, owned by the Pricing team, computes quotes from carrier rates, surcharges and route data. A quote requires several lookups and some computation, and the same route and cargo size are requested many times in a short period, especially during search and booking flows. Calling the full calculation each time puts load on PostgreSQL 15 and pushes latency toward the 120 ms p95 target. The service already uses Redis, so a cache is a natural fit.

## Decision

Pricing quotes are cached in Redis for 60 seconds.

The cache key is built from route, cargo size in TEU and the rate table version, so a change in the rate table naturally produces new keys. After the time to live expires, the next request recomputes the quote and refills the cache.

## Rationale

A short TTL gives most of the benefit, because bursts of identical requests arrive within seconds of each other, while keeping stale prices bounded to a minute at worst.

A longer TTL was rejected because rate changes would be visible too late. Carriers occasionally publish urgent rate changes, and customers should not see an outdated price for several minutes after the change.

## Consequences

- Quotes shown to customers may be up to 60 seconds old. The booking flow recomputes the price at confirmation, so the final price is never taken from the cache.
- A cold cache, for example after a restart, means a short burst of full calculations.
- The hit rate should be tracked on a Lighthouse dashboard and reviewed if it drops.
