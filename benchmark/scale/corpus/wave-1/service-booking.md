# The booking service

The booking service is the front door of Harbor. Every shipment that a customer places on the platform begins life as a booking record, and almost every other service in Harbor either reads from it or reacts to something it announces. This page describes what the service does, where it sits in the platform, what it depends on, how it is deployed and who to talk to when something is wrong.

## Ownership and technology

- The booking service is owned by the Bookings team, led by Ana Ribeiro.
- It is written in Kotlin and stores data in PostgreSQL 15.
- It listens on port 8081.
- Its code lives in the `harbor-booking` repository.

Internal callers reach the service over gRPC. Customers and partners never talk to it directly; their REST calls arrive at the public edge and are translated into gRPC requests against port 8081.

## Service level objectives

| Objective | Target |
|---|---|
| Availability | 99.9% |
| p95 latency | 300 ms |

- Availability SLO is 99.9%; p95 latency target is 300 ms.

Dashboards for both objectives live in Lighthouse, in the "Booking overview" board. Alerts that burn the error budget page through Pagerline to the Bookings on-call engineer. A page must be acknowledged within 5 minutes.

## Purpose and responsibilities

The service owns the booking aggregate: who is shipping what, between which ports, on which sailing, and at which agreed price. Concretely it is responsible for:

1. Accepting new booking requests from the web application, the mobile application and the partner API.
2. Validating a request: that the origin and destination ports are served, that the cargo is described in TEU, and that the requested sailing still has capacity.
3. Asking the pricing service for a quote and storing the accepted quote on the booking.
4. Moving the booking through its lifecycle and enforcing which transitions are legal.
5. Applying the cancellation rules.
6. Announcing important changes on Harbor Bus so other services can react.

It is deliberately not responsible for money movement (billing), for knowing where a vessel is (tracking), for sending messages to customers (notifications) or for deciding who a caller is (identity).

### Booking states

- Booking states are DRAFT, CONFIRMED, IN_TRANSIT, DELIVERED, CANCELLED.

A booking starts as DRAFT while a customer is still assembling it. Confirmation turns it into CONFIRMED, which reserves capacity. When the carrier reports the cargo has left, it becomes IN_TRANSIT, and DELIVERED once the consignee has received the goods. CANCELLED is the terminal state for a booking that will not go ahead. The detailed rules for each transition are on the booking lifecycle page.

### Cancellation

- Free cancellation is allowed up to 24 hours before departure.

After that point a customer can still ask to cancel, but the request is handled by a support agent and the carrier's cancellation terms apply. The service itself only automates the free window; anything outside it is recorded as a support case reference on the booking.

### Idempotent creation

Mobile networks are unreliable, and a customer who taps "Book" twice must not end up with two bookings. Every creation request therefore carries an idempotency key chosen by the client.

- Idempotency keys are valid for 24 hours.

Within that window a repeated request with the same key returns the original booking instead of creating a new one. If the same key is reused with a different payload, the service rejects the request with a conflict error so that the client bug is visible rather than silently masked.

## How it fits in Harbor

```
 web / mobile / partner API
            |
        (REST edge)
            |
          gRPC
            v
     booking (8081) ---> pricing (8082)
            |
            +-----> identity (8086)
            |
            +--> Harbor Bus: harbor.booking.confirmed
                      |
        +-------------+--------------+
        v             v              v
   billing      notifications     tracking
```

### Dependencies

| Dependency | Why booking needs it | Failure behaviour |
|---|---|---|
| pricing | A quote is required before a booking can be confirmed. | Confirmation fails fast with a retryable error; drafts can still be saved. |
| identity | Callers are authenticated and their organisation is resolved. | Requests are rejected; there is no anonymous mode. |
| PostgreSQL 15 | System of record for bookings. | The service reports not-ready and the load balancer drains it. |
| Harbor Bus | Event publication. | Events are written to an outbox table and published later. |

### Events

- The service publishes harbor.booking.confirmed when a booking is confirmed.

Topics follow the Harbor convention `harbor.<service>.<event>`. The confirmed event carries the booking identifier, the organisation, the sailing and the cargo quantity in TEU. Billing consumes it to open an invoice line, notifications consumes it to send the confirmation message, and tracking consumes it to start expecting position reports for the sailing. The service also publishes events for cancellations and deliveries, which follow the same naming convention.

Publication uses a transactional outbox: the event row is written in the same database transaction as the state change, and a small relay process forwards outbox rows to JetStream. This means a crash between the commit and the publish can delay an event but never lose one. Consumers must therefore be idempotent, because delivery is at least once.

## Load profile

- Peak load is 220 booking requests per second during the Monday morning rush.

The rush is driven by forwarders who batch their weekly bookings at the start of the week. Outside that window traffic is a fraction of the peak. Capacity planning is done against the peak figure with headroom, and the autoscaler is configured to add replicas on request rate before CPU becomes the limiting factor. Because the peak is predictable, the Bookings team avoids scheduling risky changes on Monday mornings.

## Data

All booking data sits in PostgreSQL 15. The main tables are bookings, booking line items (one per container group), the outbox, and a small table of idempotency keys with their expiry times. A scheduled job removes expired idempotency keys.

Nightly full backups run at 02:00 UTC and are retained for 35 days, as for every Harbor database. Restores are rehearsed by the Bookings team as part of their regular operational reviews.

Cargo quantities are always stored in TEU. A 40-foot container is 2 TEU, and the service converts at the edge so that internal code never has to guess which unit it is looking at.

## Deployment

The service is built and tested in Assembly and is deployed to both regions, `eu-north` (primary) and `eu-west` (standby). Deploys go out through the release train, which currently runs every second Thursday. A change that misses the train waits for the next one unless it is an approved hotfix.

Each deploy follows the same sequence:

1. Assembly builds the Kotlin artifact and container image and runs unit and contract tests.
2. The image is rolled out to a small canary slice of `eu-north`.
3. The Bookings engineer on duty watches the canary dashboards in Lighthouse for error rate and latency.
4. If the canary is healthy, the rollout continues to the full fleet, then to `eu-west`.
5. Database migrations are always backward compatible with the previous release, so a rollback never needs a schema rollback.

Configuration that is not secret is kept with the service. Anything secret, such as database credentials, is read from Vaultline at startup. Nobody keeps secrets in the repository.

## Operating the service

### Health and alerts

The service exposes liveness and readiness endpoints. Readiness includes a database round trip, so a database problem removes the replica from rotation rather than leaving it to return errors. Useful alerts include:

- Error budget burn for the 99.9% availability objective.
- p95 latency above target for a sustained period.
- Outbox backlog growing, which usually means the relay or Harbor Bus has a problem.
- Pricing call failure rate rising, which blocks confirmations.

### Common incidents

| Symptom | Likely cause | First action |
|---|---|---|
| Confirmations failing | Pricing unavailable or slow | Check the pricing dashboard; engage the Pricing on-call engineer. |
| Customers report duplicate bookings | Client not sending an idempotency key | Inspect request logs for the client; contact the integrator. |
| Downstream services missing confirmations | Outbox relay stalled | Restart the relay, then confirm the backlog drains. |
| Latency rising on Monday morning | Rush exceeding autoscaler response | Scale up manually and review the scaling rule afterwards. |

Incidents are classified as SEV1 (customer-facing outage), SEV2 (degraded) or SEV3 (minor). For a SEV1 the incident commander posts a status update every 30 minutes. Postmortems are due within 5 working days of a SEV1 or SEV2.

## Working on the service

Pull requests to `harbor-booking` need one approval. Tests must pass in Assembly before merge. New fields on the booking aggregate need a migration, a contract update for gRPC consumers and a note in the weekly Bookings sync so that downstream teams are not surprised.

Access to production data for debugging needs a ticket and expires after 8 hours. Prefer reading logs and traces in Lighthouse to touching the database.

## Who to contact

Ana Ribeiro leads the Bookings team and is the escalation point for design questions. For urgent operational problems, page the Bookings on-call engineer through Pagerline rather than messaging individuals.
