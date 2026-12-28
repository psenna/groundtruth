# Runbook: notification delivery failure

The notifications service, owned by the Messaging team, sends email and other messages to customers and partners: booking confirmations, delivery updates and invoice notices. It is a Node.js service backed by Redis. Messages are handed to an external email provider (Sendwave) for delivery. This runbook covers what to do when customers report missing messages or the failure alert fires.

## Order of investigation

Check provider status first, then the harbor.notifications.failed topic.

### 1. Provider status

Open the Sendwave status page and the provider panel on the notifications dashboard in Lighthouse. If the provider reports an incident or our send error rate is close to 100%, the cause is almost certainly on their side. In that case do not touch the service. Post a note in the incident channel, tell customer support that delivery is delayed, and wait for the provider to recover. Messages queue safely while this happens.

### 2. The failed topic

If the provider looks healthy, inspect the harbor.notifications.failed topic on the Harbor Bus. Each failure event carries the message type, recipient domain and the error returned. Group by error to see patterns:

| Pattern | Likely cause |
|---|---|
| Many errors for one recipient domain | The domain is rejecting or throttling us |
| Template rendering errors | A recent template change |
| Authentication errors | Provider credential problem in Vaultline |
| Timeouts across all domains | Network or provider degradation |

For credential problems, ask the platform on-call to check the secret in Vaultline. Never paste a credential into a chat or ticket.

## Retry behaviour

Failed messages are retried up to 5 times. Retries use increasing delays so a brief provider hiccup is absorbed without any action from you. A message that fails with a permanent error, such as an invalid address, is not retried and is recorded as undeliverable.

After the retries a message goes to harbor.dlq. Messages in the dead-letter topic are kept so they can be examined and re-sent once the cause is fixed. They are not delivered automatically again.

## Re-sending from the dead-letter topic

1. Fix the underlying cause, for example correct the template or wait for the provider to recover.
2. Review a sample of dead-lettered messages to confirm they are still relevant. A delivery update from three days ago may no longer be useful.
3. Use the replay control on the dashboard to re-publish the selected messages. Replay in batches and watch the failure rate.
4. Skip messages tied to bookings that have since reached `DELIVERED` or `CANCELLED` when the content would now be misleading.

## Communication

If delivery was delayed for more than an hour, notify customer support so they can answer inquiries. Booking confirmations are the most time-sensitive message type, so prioritise replaying those first.

## Escalation

Page the Messaging lead, Lucia Fernandes, if the dead-letter topic grows faster than you can examine it, or if template changes are suspected. Record the cause and the number of affected messages in the incident notes for later review.
