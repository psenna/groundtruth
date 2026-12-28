# INC-106 partner gateway overload

## Summary

INC-106 was a SEV2 lasting 55 minutes. The partner gateway became overloaded and slow, which degraded API responses for many partners at once. Customer-facing booking in the web app was not affected, because it does not go through the gateway.

## Impact

- Partners saw slow responses and timeouts on shipment status and booking calls.
- A number of partner webhooks were delayed and then delivered in a burst after recovery.
- No data was lost, and no bookings were duplicated.

## Timeline

Times are UTC on the day of the incident.

| Time | Event |
|---|---|
| 14:05 | Latency on the gateway starts to climb. |
| 14:12 | Pagerline pages the on-call engineer for the gateway. |
| 14:20 | SEV2 declared; the gateway is seen to be saturated. |
| 14:35 | Traffic analysis points to one partner as the dominant source of load. |
| 14:50 | The partner's credentials are temporarily suspended and the partner is contacted. |
| 15:00 | Latency returns to normal and the incident is closed. |

## Root cause

A partner sent 4000 requests per minute before the new limit existed. The partner's integration had a polling loop that restarted aggressively after errors, so a slowdown caused still more requests and made the slowdown worse. The gateway at that time had only a coarse protection, which did not stop a single partner from consuming most of its capacity.

## Resolution

Suspending the partner's access restored normal service. After talking with the partner, their team corrected the loop to back off on errors and agreed to use webhooks for status updates. Access was restored the next morning.

## What went well

- The on-call engineer found the dominant source quickly using the per-partner traffic dashboard.
- Other partners recovered without any action on their side.

## What went badly

- Suspending access was a manual step that depended on one person knowing where to find it.
- The partner had no warning that its traffic was unusual before the overload.

## Action items

- Action: introduce per-partner burst limits; owner Hassan Qureshi.
- Add an alert for any partner that sustains unusually high traffic, so partner managers can reach out earlier.
- Document the suspension procedure in the gateway runbook.

The postmortem was completed within the required period.

## Detection and response notes

The traffic dashboard that grouped requests per partner was the key tool. Without it the team would have had to read raw logs, which takes far longer. The on-call engineer noted that the dashboard had been added only a few months earlier and recommended that every service with external callers have an equivalent.

Communication to partners was handled by the Integrations team. A short notice was sent to all partners during the incident, and a longer explanation followed once the postmortem was complete. The partner at the centre of the overload was contacted directly and was cooperative.

## Contributing factors

- The integration's retry logic had no backoff, so errors multiplied traffic.
- The gateway shared capacity across all partners, with no isolation between them.
- Partners were not warned when their traffic became unusual.

## Lessons

- A limit that applies per partner protects everybody else from one badly behaved client.
- A limit alone is not enough; short bursts need their own handling so that legitimate spikes do not cause throttling.
- Suspension of a partner should be a documented, quick procedure with a clear owner.
