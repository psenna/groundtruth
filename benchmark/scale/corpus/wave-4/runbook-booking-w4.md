# Runbook: stuck bookings

**Owner:** Bookings team
**Service:** booking

This runbook covers bookings that do not progress through their normal states: `DRAFT`, `CONFIRMED`, `IN_TRANSIT`, `DELIVERED` and `CANCELLED`. Most stuck bookings are harmless drafts that a customer abandoned. A few are real problems such as a confirmation that did not complete.

## Symptoms

- A customer reports that a booking stays in `DRAFT` after they paid or confirmed.
- The "oldest draft" panel in Lighthouse shows a growing age.
- Support finds a booking whose state does not match the carrier's record.

## Background

Drafts are meant to be temporary. A booking stuck in DRAFT past 72 hours is expired by the nightly job. Expiry moves the booking to `CANCELLED` and releases any held capacity, so most abandoned drafts clean themselves up without anyone acting.

Booking creation is protected by idempotency keys, which are valid for 24 hours. A client that retries within that period gets the original booking back rather than a second one. This matters when you decide whether a draft is a duplicate.

## Diagnosis

1. Find the booking by id and read its state history. Check when the last transition happened.
2. If the booking is in `DRAFT` and younger than 72 hours, check whether the customer is still working on it. Do nothing if so.
3. If the customer says they confirmed, look for a failed confirmation in the booking logs. Common causes are a timeout calling pricing or a payment step that did not return.
4. Look for a second booking created with the same idempotency key. If one exists, the stuck one is a duplicate.
5. Check whether the booking is blocked by a carrier error. If so, follow the carrier escalation process rather than changing the booking.

## Resolution

### Abandoned or duplicate drafts

Wait for the nightly job when the booking is not urgent. Use `harborctl booking expire <id>` for a manual expiry. The command moves the booking to `CANCELLED` and prints the result. It refuses to act on a booking that is not in `DRAFT`, so it is safe to run against a wrong id.

### Confirmation that did not complete

Do not expire the booking. Re-run the confirmation from the admin tool, which is idempotent, and check that the state becomes `CONFIRMED`. If the retry fails again, collect the booking id and the error and escalate to the Bookings on-call engineer.

## Escalation

Page the Bookings on-call engineer through Pagerline if more than a handful of bookings are stuck at once, or if new bookings are being created but never reach `CONFIRMED`. That pattern points to a service problem, not to individual bookings, and may need an incident.

## Notes

- Never edit booking states directly in the database.
- Record any manual expiry in the support ticket so the customer can be told.

## Worked example

A customer reports a draft created on Monday morning that they believed was confirmed. On Wednesday afternoon it is about 56 hours old, so the nightly job will not touch it yet. The logs show a timeout when calling pricing during confirmation. The engineer re-runs the confirmation from the admin tool, sees the state become `CONFIRMED`, and notes the ticket. No expiry is used, because expiring a real booking would cancel it and release the capacity.

## Related checks

- Compare the booking with the carrier record if the state is `IN_TRANSIT` or later.
- Confirm that held capacity was released after any expiry.
- If many drafts are old at once, check whether the nightly job ran at all.
