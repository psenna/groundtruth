# ADR-002: Harbor Bus on NATS JetStream

## Status

Status accepted.

## Context

Harbor services need to tell each other about things that happened: a booking was confirmed, a container was scanned, an invoice was issued. Calling every interested service directly creates tight coupling and makes failures spread. We wanted an asynchronous bus with persistence, so that a consumer that is briefly down can catch up when it returns, and with a small enough operational footprint for a platform team of our size.

## Decision

Harbor Bus is built on NATS JetStream. It is the single event backbone for the platform, and services publish domain events to it rather than writing to each other's datastores.

Topics are named harbor.<service>.<event>. The first part identifies the publishing service and the last part names the event, so a consumer can tell at a glance where a message comes from. The publishing service owns the schema of its events, and changes to a schema must be backwards compatible or be introduced under a new event name.

Messages are retained for 7 days. This gives a consumer that was down over a long weekend enough time to recover without a manual replay, while keeping storage costs low. Anything that must be kept longer belongs in the owning service's own datastore, not on the bus.

## Alternatives considered

Kafka was rejected because of the operational cost of running it. It would need dedicated expertise for cluster management and upgrades, and our expected volumes do not need its throughput. A managed cloud queue was also discussed, but it would tie the platform to one provider and make the standby region harder to run in the same way as the primary.

## Consequences

- Consumers must handle duplicate delivery, so handlers are written to be idempotent.
- Failed messages are moved aside rather than blocking the stream, and the operations team watches consumer lag in Lighthouse.
- Teams agree event names and payloads in review before publishing, because topic names become part of the platform contract.
- The platform team owns the JetStream cluster in both regions and provides scaling and monitoring tools to everyone else.
