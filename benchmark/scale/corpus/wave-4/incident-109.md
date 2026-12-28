# INC-109 booking database failover

## Summary

INC-109 was a SEV1 lasting 31 minutes. During a planned failover of the booking database, the service could not serve writes correctly for part of that time, and customers were unable to confirm new bookings. This postmortem follows the usual blameless format and is due within 5 working days of a SEV1.

The booking service is owned by the Bookings team under Ana Ribeiro, is written in Kotlin and uses PostgreSQL 15.

## Impact

- Customers could not create or confirm bookings for the duration of the incident.
- Booking states already stored (`DRAFT`, `CONFIRMED`, `IN_TRANSIT`, `DELIVERED`, `CANCELLED`) stayed readable, but some recent changes were missing after the failover.
- Idempotency keys for booking creation, which are valid for 24 hours, let most retried requests complete safely once service returned, so duplicates were avoided.
- Support received calls from several large customers and used the status page for answers.

## Timeline

All times are in UTC on the day of the incident.

| time | event |
|---|---|
| 09:12 | Planned failover of the primary booking database starts |
| 09:14 | Error rate on booking writes climbs; Pagerline pages the on-call engineer |
| 09:17 | Page acknowledged, within the 5 minute target; SEV1 declared |
| 09:25 | Incident lead identifies missing recent writes on the new primary |
| 09:35 | Decision to pause traffic and let the new primary catch up |
| 09:43 | Writes verified and traffic restored; incident closed shortly after |

Status updates went out to the incident channel throughout, following the SEV1 cadence in force at the time.

## Root cause

Root cause: replication lag of 40 seconds at failover.

The standby that was promoted had not applied the last 40 seconds of writes from the old primary. Nothing in the failover procedure checked lag before promoting. The planned failover was started at a busy time, and the lag had been growing for several minutes without anyone looking at it.

## What went well

- The page was acknowledged quickly and the SEV1 was declared early.
- Idempotency keys limited the damage from client retries.
- Backups, including the nightly full backup at 02:00 UTC, were not needed, but their availability was confirmed during the incident.

## What went badly

- The failover runbook said nothing about replication lag.
- The Lighthouse board showed lag, but no alert existed for it.
- Recovering the missing writes required manual comparison, which took most of the incident.

## Action items

- Action: block failover above 5 seconds of lag; owner Ana Ribeiro.
- Add a lag alert to Pagerline for the booking database, owned by the Bookings team.
- Update the failover runbook with a pre-flight lag check and a rule about busy hours.
- Rehearse the failover in the standby region and share the findings.

## Lessons for other teams

Any service with a database standby should ask the same question the Bookings team is now asking: what does promotion assume about the state of the standby, and where is that assumption checked? Planned maintenance deserves a pre-flight checklist just as much as an emergency does, and the checklist should be written down where the on-call engineer will actually find it.

The team also noted that the first ten minutes were spent on symptoms rather than on the failover that had just happened. Anyone paged during a maintenance window should start by asking what changed in the last half hour.

## Follow-up review

The Bookings team will report progress on the action items at the next engineering review and confirm when the lag check has been exercised in the standby region. The postmortem stays open until each item has an owner and a date recorded in the team tracker.
