# Release notes 2.5

Monthly release notes for Harbor version 2.5, shipped in March. This release focused on making booking creation safer to retry and on giving customers a predictable window for the quotes they receive.

## Highlights

- Version 2.5 introduced idempotency keys for booking creation.
- Pricing quotes now include a 15-minute validity window.

## Booking: idempotency keys

Clients creating a booking can now send an idempotency key with the request. If the same key arrives again, the booking service returns the booking created by the first request instead of creating a second one. This removes a long-standing source of duplicate bookings when a mobile client lost its connection mid-request and retried.

Practical points for integrators:

- Send the key in a request header on every create call, and generate a fresh key for each new booking.
- Reuse the same key only when retrying the same request. Reusing a key with a different payload is rejected with a conflict response.
- Keys are valid for 24 hours. After that window a repeated key is treated as a new request.

The booking service stores keys alongside the booking record, so no new datastore was introduced.

## Pricing: quote validity

Every quote returned by the pricing service now carries an expiry timestamp. Quotes include a 15-minute validity window, counted from the moment the quote is generated. A booking that references an expired quote is asked to request a fresh one. The booking form shows a countdown so customers know how long they have left.

This does not change how rates are calculated. The fuel surcharge remains 8.5% of the base rate, and it is shown as its own line on the quote.

## Upgrade notes

| Area | Change | Action required |
|---|---|---|
| Booking API | Optional idempotency header | None, but recommended for all clients |
| Pricing API | New `expires_at` field on quotes | Clients should stop caching quotes beyond the expiry |
| Web app | Quote countdown | None |

## Rollout

The release went out region by region, starting with the standby region and ending with the primary. No downtime was needed. Support was briefed on the new conflict response so they can explain it to partners who reuse keys incorrectly.

## Known issues

- The countdown on the quote screen can drift by a few seconds on devices with inaccurate clocks. The server remains the source of truth for expiry.
- Partner SDKs do not generate idempotency keys automatically yet; this is planned for a later release.

## Frequently asked questions

**What happens if a client sends the same key twice at nearly the same moment?** The booking service takes a lock on the key, so only one request creates the booking. The second request waits briefly and then receives the same response as the first.

**Does a failed first request consume the key?** No. If the first request failed before a booking was created, the retry is processed normally and may succeed.

**Can a customer see an expired quote?** The quote stays visible in the history of the session, marked as expired, but cannot be used to confirm a booking.

**Do partners get the same behaviour?** Yes. The partner-facing booking endpoint accepts the same header and applies the same rules.

## Support guidance

Support agents who receive a report of a duplicate booking should first ask whether the client retried a request. Since this release, true duplicates caused by retries should be rare when the client sends keys. Agents should record the client name and version in the ticket, so the Bookings team can follow up with the integrator.
