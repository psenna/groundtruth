# The notifications service

The notifications service is how Harbor talks to people. When a booking is confirmed, when a vessel is delayed, when an invoice is ready, this is the service that composes and delivers the email or text message.

## Ownership and technology

- The notifications service is owned by the Messaging team, led by Lucia Fernandes.
- It is written in Node.js and stores data in Redis.
- It listens on port 8085.
- The code lives in the `harbor-notifications` repository.

Redis holds the delivery queues, the per-recipient rate counters and short-lived delivery state. Because messages are reproducible from the events that caused them, the service does not keep a long-term message archive.

## Service level objectives

- Availability SLO is 99.5%; p95 latency target is 800 ms.

These are the most relaxed objectives on the platform, since a message that arrives a few seconds late rarely matters. Lighthouse has a "Notifications overview" board and alerts page the Messaging on-call engineer through Pagerline.

## How messages are produced

The service is mostly event driven. It subscribes to topics on Harbor Bus, such as `harbor.booking.confirmed`, picks a template for the event, fills it in and queues the message for the right channel. Other services can also call it over gRPC when they need to send something directly.

### Email

- Email is sent through the provider Sendwave.

The service hands finished messages to the provider over its API and records the provider's acknowledgement. Bounces and complaints reported by the provider are used to suppress further mail to that address.

### SMS

- SMS messages are limited to 160 characters per segment.

Templates for SMS are written to fit one segment where possible. Longer text is split into multiple segments, and each segment is billed separately by the provider, so the Messaging team reviews template wording with cost in mind.

## Reliability

- Messages that fail are retried up to 5 times with exponential backoff.

After the fifth failed attempt, the message is marked undeliverable, the reason is recorded, and a counter is incremented that feeds a Lighthouse panel. Undeliverable messages are not retried automatically again; an engineer can replay them from the queue once the cause is understood.

## Dependencies

| Dependency | Use |
|---|---|
| Redis | Queues, rate counters, delivery state |
| Harbor Bus | Source of events to notify about |
| Sendwave | Email delivery |
| SMS provider | Text message delivery |
| identity | Verifies internal callers |

## Deployment

The service is built in Assembly and deployed to `eu-north` (primary) and `eu-west` (standby) through the release train, every second Thursday. Provider credentials are read from Vaultline.

## Operating notes

- A growing queue depth with a normal error rate usually indicates a slow provider; check the provider status first.
- Template changes should be previewed with the Messaging team before release.
- Incidents are classed SEV1 (customer-facing outage), SEV2 (degraded) or SEV3 (minor).

Pull requests to `harbor-notifications` need one approval.
