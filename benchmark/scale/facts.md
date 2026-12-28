# Fact sheet — Meridian Freight / Harbor

Shared by every document in `corpus/`. Authors must not contradict it, and a
document that states one of these values must state it exactly as written here.
Anything not listed is invented *inside that one document* and must not be a
value another document could also state (no second owner, port, SLO or date for
the same thing).

Meridian Freight is a fictional freight-booking company. **Harbor** is its
platform: customers book and track container shipments; carriers and partners
connect through an API.

## Services

| service | team | lead | language | datastore | port | availability SLO | p95 latency target |
|---|---|---|---|---|---|---|---|
| booking | Bookings | Ana Ribeiro | Kotlin | PostgreSQL 15 | 8081 | 99.9% | 300 ms |
| pricing | Pricing | Tomas Weber | Go | Redis and PostgreSQL 15 | 8082 | 99.95% | 120 ms |
| tracking | Tracking | Priya Nair | Go | TimescaleDB | 8083 | 99.9% | 200 ms |
| billing | Billing | Marcus Osei | Java | PostgreSQL 15 | 8084 | 99.99% | 500 ms |
| notifications | Messaging | Lucia Fernandes | Node.js | Redis | 8085 | 99.5% | 800 ms |
| identity | Identity | Jonas Eriksen | Kotlin | PostgreSQL 15 | 8086 | 99.99% | 150 ms |
| search | Discovery | Mei Tanaka | Python | OpenSearch | 8087 | 99.5% | 400 ms |
| partner-gateway | Integrations | Hassan Qureshi | Go | PostgreSQL 15 | 8088 | 99.9% | 600 ms |

Each service lives in its own repository named `harbor-<service>`.

## Platform

- Cloud: Meridian runs in two regions, `eu-north` (primary) and `eu-west` (standby).
- Event bus: "Harbor Bus", built on NATS JetStream. Topics are named `harbor.<service>.<event>`.
- Internal calls use gRPC; external APIs use REST with JSON.
- Secrets are stored in "Vaultline", the company secret store. Nobody keeps secrets in repositories.
- Dashboards live in "Lighthouse", the observability stack; alerts page through "Pagerline".
- CI/CD runs on "Assembly", the pipeline tool. Deploys go out through the release train.
- Engineering headcount is 64, in 8 teams (one per service).

## Values that change (the later value is the current one)

| id | what | old value (first stated in wave) | new value (stated in wave) |
|---|---|---|---|
| C1 | booking p95 latency target | 300 ms (1) | 250 ms (3) |
| C2 | billing team lead | Marcus Osei (1) | Grace Okafor (3) |
| C3 | pricing cache TTL | 60 seconds (2) | 30 seconds (4) |
| C4 | notification email provider | Sendwave (1) | Postline (3) |
| C5 | tracking data retention | 90 days (2) | 180 days (4) |
| C6 | identity access-token lifetime | 15 minutes (1) | 10 minutes (3) |
| C7 | SEV1 status update cadence | every 30 minutes (1) | every 20 minutes (4) |
| C8 | free cancellation window for bookings | 24 hours (1) | 12 hours (3) |
| C9 | search index refresh interval | 5 minutes (2) | 1 minute (4) |
| C10 | partner-gateway rate limit per partner | 100 requests per minute (2) | 300 requests per minute (3) |
| C11 | release train | every second Thursday (1) | every Tuesday (4) |
| C12 | on-call handoff day | Monday (1) | Wednesday (4) |

The old value appears only in documents of the earlier wave (or as an explicit
"was X" in the change document). Later documents state the new value only.

## Fixed constants (never change)

- Booking states: `DRAFT`, `CONFIRMED`, `IN_TRANSIT`, `DELIVERED`, `CANCELLED`.
- Fuel surcharge: 8.5% of the base rate.
- Cargo unit: TEU (twenty-foot equivalent unit); a 40-foot container is 2 TEU.
- SEV levels: SEV1 (customer-facing outage), SEV2 (degraded), SEV3 (minor).
- Page acknowledgement: 5 minutes. Handoff time: 10:00 UTC.
- Pull requests to `billing` and `identity` need two approvals; all others need one.
- Backups: nightly full backup at 02:00 UTC, retained 35 days.
- Postmortems are due within 5 working days of a SEV1 or SEV2.
- Customer-facing SLA credit: 10% of the monthly fee per missed 99.9% month.
- Idempotency keys for booking creation are valid for 24 hours.
- Access to production needs a ticket and expires after 8 hours.
