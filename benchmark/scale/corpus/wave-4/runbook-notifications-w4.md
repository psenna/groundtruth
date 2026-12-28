# Runbook: provider outage

**Owner:** Messaging team
**Service:** notifications

This runbook describes what to do when the email provider used by notifications is unavailable or failing. Notifications covers booking confirmations, tracking updates and invoice emails, so an outage is noticed quickly by customers even though it rarely stops them from booking.

## Provider setup

Postline is the primary email provider. Notifications sends mail through its API and receives delivery events back through a webhook. Messages are first written to a Redis-backed queue, and workers send them one at a time.

There is no secondary provider; mail is queued for up to 24 hours. This is a deliberate trade-off: a second provider would add cost and complexity, and almost all outages are shorter than a day. Messages still undelivered after 24 hours are dropped and logged as expired.

## Detecting an outage

- The send error rate panel in Lighthouse rises above its usual level.
- The queue depth keeps growing instead of draining.
- The provider's status page reports an incident.
- Pagerline pages the Messaging on-call engineer.

## Procedure

1. Acknowledge the page within 5 minutes.
2. Confirm that the cause is the provider and not Harbor: check the status page and look at the error responses in the worker logs. Timeouts and server errors point at the provider; authentication errors point at our configuration.
3. Do not restart the workers repeatedly. They already retry with backoff, and restarts only add noise.
4. Watch the queue depth. It should grow while the provider is down and no messages should be lost.
5. Post an update in the incident channel. For a long outage, tell support so they can answer customers who ask about missing emails.
6. If the outage approaches the 24 hour limit, tell the Messaging lead, because expiry will start to drop messages.

## Recovery

Queued mail is sent in order when the provider recovers. Workers resume automatically, and the order of the queue is preserved so older messages go out first. A recovery can produce a large burst of sends, so watch the provider's rate responses and let the workers back off instead of raising concurrency.

After recovery, confirm that the queue is empty, that the delivery events are coming back, and that no messages expired.

## Time-sensitive messages

Some messages lose their value when late, for example a one-time login code. These should not wait for a long queue. If the outage is long, tell Identity so that users are offered another way to sign in, and do not resend old codes after recovery.

## Follow-up

Record the duration and the number of delayed messages. If the provider caused a customer-facing problem, classify it by the normal SEV levels and write a postmortem within 5 working days for a SEV1 or SEV2.

## Quick reference

| Question | Answer |
|---|---|
| Who owns the service | Messaging team |
| Where do queued messages live | Redis |
| How long are they kept | Up to 24 hours |
| What order are they sent | In the order they were queued |
| Who to page | The Messaging on-call engineer |
