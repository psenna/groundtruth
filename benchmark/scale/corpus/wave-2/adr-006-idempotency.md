# ADR-006: Idempotency keys for booking creation

## Status

Status accepted

## Context

Customers and partner systems create bookings over unreliable networks. When a client times out while creating a booking, it cannot know whether the booking was created. Retrying blindly risks a duplicate booking, which means a duplicate charge later and a confused customer. Support has seen this most often with partner integrations that retry automatically.

## Decision

Booking creation requires an Idempotency-Key header. The client generates the key, for example a random identifier per booking attempt, and sends it with `POST` to the booking service.

- Booking creation requires an Idempotency-Key header
- Keys are valid for 24 hours
- A repeated key returns the original response

The booking service stores the key together with the request fingerprint and the response it produced, in its PostgreSQL 15 database. If the same key arrives again with the same request body, the stored response is returned and no new booking is created. If the same key arrives with a different body, the service answers with a conflict error so that client bugs are visible instead of hidden.

## Consequences

- Clients must generate and persist a key before the first attempt, so that a retry after a crash reuses it.
- Requests without the header are rejected with a client error once the rollout finishes.
- A small table of keys grows with booking volume and is cleaned up after expiry.
- Retried calls are cheap, since they return a stored response.

## Alternatives considered

Deduplicating on booking content was rejected because two legitimate bookings can be identical. Server-generated tokens needing an extra round trip were rejected as too slow for partners.
