# The pricing service

The pricing service answers one question for the rest of Harbor: what should this shipment cost? It is called whenever a customer asks for a quote and again when a booking is confirmed, so it sits on the critical path of the booking flow and is held to a tight latency target.

## Ownership and technology

- The pricing service is owned by the Pricing team, led by Tomas Weber.
- It is written in Go and stores data in Redis and PostgreSQL 15.
- It listens on port 8082.
- The code lives in the `harbor-pricing` repository.

PostgreSQL 15 is the system of record for rate tables, surcharge definitions and the history of issued quotes. Redis holds computed lookups in memory so that repeated quotes for popular lanes do not touch the database.

## Service level objectives

- Availability SLO is 99.95%; p95 latency target is 120 ms.

These are among the strictest objectives on the platform because a slow quote makes the whole booking screen feel slow. Lighthouse carries a "Pricing overview" board, and burn-rate alerts page the Pricing on-call engineer through Pagerline.

## How a quote is computed

- Quotes are computed from a base rate plus a fuel surcharge of 8.5%.

The base rate depends on the lane (origin and destination port), the container type and the quantity in TEU. A 40-foot container counts as 2 TEU. The fuel surcharge is 8.5% of the base rate and is added to every quote. Other surcharges, such as seasonal ones, are layered on top by the same engine and are described on the pricing concepts page.

The calculation is a pure function of the rate tables and the request, which makes it easy to test: the same inputs always give the same price. The service returns the total together with a breakdown so that the booking service and the customer can see how the number was built.

## Rate tables

Rate tables are maintained by the commercial team and loaded into PostgreSQL. Because the engine reads them heavily, a copy is kept in memory.

- Rate tables are reloaded every night at 03:30 UTC.

The reload happens shortly after the nightly backups and builds the new tables aside before switching to them, so quotes are never served from a half-loaded table. If a reload fails, the service keeps serving the previous tables and raises an alert; a stale table is considered better than no quote.

## Dependencies

| Dependency | Use |
|---|---|
| Redis | In-memory cache of computed lookups |
| PostgreSQL 15 | Rate tables, surcharges, quote history |
| booking | The main caller, over gRPC |
| partner-gateway | Passes partner quote requests through |

Pricing itself calls no other Harbor service in the request path, which keeps its failure modes simple: if its own datastores are healthy, it can answer.

## Deployment

The service is built in Assembly and deployed to `eu-north` (primary) and `eu-west` (standby). Releases go out on the release train, every second Thursday. Secrets such as database credentials are read from Vaultline at startup.

## Operating notes

- If p95 latency rises, check the Redis hit rate first; a cold cache after a restart is the most common cause.
- If quotes look wrong, compare the active rate table version with the commercial team's latest publication before suspecting code.
- For incidents, SEV1 is a customer-facing outage, SEV2 is degraded service and SEV3 is minor.

Pull requests to `harbor-pricing` need one approval.
