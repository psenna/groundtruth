# INC-107 notification storm

## Summary

INC-107 was a SEV3 lasting 35 minutes. A fault in the notifications service caused customers to receive the same email many times over. No data was lost and no other services were affected, but the volume of complaints was high and customers were annoyed.

## What happened

A retry loop sent 18000 duplicate emails. A downstream call used to record that an email had been handed to the provider began to time out. The service treated the timeout as a failure of the send itself and retried, even though the email had already been accepted. Every retry produced another copy, and the retries continued until the queue was drained and the sender was paused.

## Timeline

Times are UTC on the day of the incident.

| Time | Event |
|---|---|
| 11:02 | The first timeouts appear on the status recording call. |
| 11:10 | Support reports customers receiving repeated confirmations. |
| 11:14 | Pagerline pages the on-call engineer for notifications. |
| 11:25 | The team pauses the email sender and clears the retry queue. |
| 11:37 | The recording call is fixed and sending resumes with the corrected logic. |

## Impact

- Several thousand customers received repeated copies of the same message.
- The email provider's sending reputation was briefly at risk, and the provider was informed.
- Support sent a short apology to affected customers.

## Root cause

The service had no memory of what it had already sent, so any retry was treated as new. The failure of a bookkeeping step should not have caused the message itself to be sent again.

## Action items

- Action: add a deduplication window of 10 minutes.
- Separate the send step from the bookkeeping step so a failure in recording does not trigger a resend.
- Add an alert on the rate of identical messages to the same recipient.

## Customer communication

Support prepared a short apology and a note explaining that no action was required from customers. Customers who asked were reassured that their bookings were not duplicated; only the emails were. Support also checked that no duplicated email contained anything beyond the original confirmation text.

## Lessons

- Retries need an idempotency story just like requests do. Anything that can be sent twice should carry an identifier that lets the service recognise a repeat.
- Time-limited memory of recent sends is cheap and prevents a large class of repeat-send faults.
- An alert on repeated identical messages would have caught this earlier than the first customer report.
