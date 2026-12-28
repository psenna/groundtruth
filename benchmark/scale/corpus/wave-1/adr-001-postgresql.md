# ADR-001: PostgreSQL as the default datastore

## Status

Status accepted.

## Context

Harbor is made of several services, and most of them keep relational data: bookings, invoices, accounts and partner records. Each team was choosing its own database, which made it harder to share tooling, backups and knowledge. We wanted one well-understood default so a new service could start quickly and an engineer could move between teams without relearning how data is stored.

## Decision

PostgreSQL 15 is the default datastore for services that need relational data. New services start with PostgreSQL unless there is a clear reason to use something else. Specialised needs, such as time-series data, caching or full-text search, may use a purpose-built store, but the team records the reason in its own ADR.

## Alternatives considered

Alternatives considered were MySQL and MongoDB.

- MySQL is capable, but the team already had deeper operational experience with PostgreSQL, and its handling of rich data types and transactional schema changes suited our needs better.
- MongoDB offers flexible documents, but most Harbor data is strongly structured and benefits from constraints and joins, which a relational database provides directly.

## Consequences

- Shared tooling for backups, failover and monitoring can be built once and used by every team.
- Engineers can move between services with little retraining.
- Teams must manage schema migrations carefully so that a previous release keeps working after a migration.
- Services with unusual access patterns still need their own decision, which costs a short discussion but keeps the default honest.
