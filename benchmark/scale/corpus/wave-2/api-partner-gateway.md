# partner-gateway API reference

The partner-gateway service, written in Go and run by the Integrations team, is the single entry point for external partners: carriers, freight agents and software vendors that connect their systems to Harbor. It authenticates partners, applies limits, translates partner-friendly requests into calls to internal services, and returns results over REST with JSON. This page is the reference for partner developers and for internal staff who support them.

## Base URLs

Production and sandbox are separate environments with separate credentials and separate data.

| Environment | Base URL |
|---|---|
| Production | `https://api.meridian-freight.example` |
| Sandbox | `https://sandbox.api.meridian-freight.example` |

Sandbox base URL is sandbox.api.meridian-freight.example. Use it for development and testing. Data in the sandbox is synthetic and is reset regularly, so do not rely on bookings created there surviving. Keys issued for one environment do not work in the other.

All paths below are relative to the base URL and begin with `/v1/partner`. Only HTTPS is accepted.

## Authentication

Partners authenticate with signed API keys in the X-Harbor-Key header.

Each key has a public identifier and a secret part. Requests carry the identifier in the `X-Harbor-Key` header. The request is then signed with the secret part, and the signature goes in the `X-Harbor-Signature` header together with an `X-Harbor-Timestamp` header holding the current time in seconds since the epoch. The service rejects requests whose timestamp differs from its own clock by more than five minutes, which protects against replay.

How to sign a request:

1. Build a string from the HTTP method, the path including the query string, the timestamp and the raw request body, separated by newline characters.
2. Compute an HMAC of that string with the secret part of your key.
3. Encode the result as lowercase hexadecimal and send it in `X-Harbor-Signature`.

Keys are created and rotated by the Integrations team on request. A partner may hold several keys, for example one per environment or one per system. When rotating, the new key is issued first and both work during an overlap, after which the old key is retired. Partners must store the secret part in their own secret manager and never in source control. If a key may have leaked, ask for it to be disabled immediately.

## Rate limiting

The rate limit is 100 requests per minute per partner. The limit is shared by all keys belonging to the same partner. When it is exceeded, the service answers with HTTP 429 and a `Retry-After` header giving the number of seconds to wait. Every response also carries `X-RateLimit-Remaining`, which tells you how many requests are left in the current minute, so clients can slow down before they are throttled.

Good practice:

- Prefer webhooks and bulk endpoints to polling.
- Spread scheduled jobs over the minute instead of firing them together.
- Honour `Retry-After` instead of retrying immediately.
- Cache reference data such as port codes.

A higher limit can be requested through the Integrations team, which reviews the business reason and expected volume.

## Creating bookings

POST /v1/partner/bookings creates a booking on behalf of a partner.

The request body contains the shipper and consignee details, the origin and destination port codes, the cargo size in TEU (a 40-foot container is 2 TEU), the earliest ready date and an optional `partner_reference`. The call requires an `Idempotency-Key` header; repeating a request with the same key returns the original result instead of creating a second booking.

A successful call returns HTTP 201 with the booking identifier, its state, and the price including the fuel surcharge of 8.5% of the base rate. New bookings start in state `DRAFT` and move to `CONFIRMED` when the partner confirms them or when the contract allows automatic confirmation. The full list of states is `DRAFT`, `CONFIRMED`, `IN_TRANSIT`, `DELIVERED` and `CANCELLED`.

Related endpoints:

| Method and path | Purpose |
|---|---|
| GET /v1/partner/bookings | List bookings created by this partner |
| GET /v1/partner/bookings/{id} | Read one booking |
| POST /v1/partner/bookings/{id}/confirm | Confirm a draft booking |
| POST /v1/partner/bookings/{id}/cancel | Cancel a booking |

A partner can only read and change bookings it created itself. Requests for other bookings return HTTP 404 rather than 403, so existence is not disclosed.

## Quotes

POST /v1/partner/quotes returns a price for a lane and cargo size without creating a booking. Quotes are time-limited, and a booking that refers to an expired quote is rejected. Partners that quote often should keep an eye on the rate limit, since each quote counts as one request.

## Shipment events and webhooks

GET /v1/partner/shipments/{id}/events returns tracking events for a shipment belonging to one of the partner's bookings, newest first, paginated with a cursor.

Partners can register a webhook with POST /v1/partner/webhooks. Events are posted to the registered URL as JSON, signed so the receiver can verify them. Delivery is retried with growing delays when the receiver does not answer with a 2xx status, and events may arrive more than once, so receivers should deduplicate by event identifier.

## Errors

Errors use a standard envelope with `code`, `message` and `request_id`. Quote the `request_id` when asking for help.

| HTTP status | code | Meaning |
|---|---|---|
| 400 | INVALID_REQUEST | A field is missing or malformed |
| 401 | INVALID_KEY | Key unknown, disabled or signature wrong |
| 401 | STALE_TIMESTAMP | Timestamp is too far from server time |
| 403 | FORBIDDEN | The key is not allowed to use this endpoint |
| 404 | NOT_FOUND | Resource does not exist for this partner |
| 409 | IDEMPOTENCY_CONFLICT | Key reused with a different body |
| 429 | RATE_LIMITED | Rate limit exceeded |
| 502 | UPSTREAM_ERROR | An internal service failed; retry later |

## Versioning and changes

The API is versioned in the path. Within a version, the Integrations team only adds fields and endpoints; clients must ignore fields they do not recognise. Breaking changes ship in a new version, and the older version stays available for a long overlap period announced to partners in advance.

## Onboarding checklist

1. Sign the integration agreement and nominate a technical contact.
2. Receive sandbox keys from the Integrations team.
3. Implement signing and test calls against the sandbox base URL.
4. Create and confirm a test booking, and receive its events.
5. Show correct handling of 429 responses and of idempotency keys.
6. Receive production keys and agree on the expected volume.

## Support

Partners contact the Integrations team through the partner support channel. The team lead is Hassan Qureshi. Include the `request_id`, the time of the call and the key identifier, but never the secret part of a key or a signature.

## Service targets

The gateway targets a 95th percentile latency of 600 ms and an availability of 99.9%. Latency includes the time spent in the internal services the gateway calls on the partner's behalf, so heavy endpoints such as quotes may sit near the upper end during busy periods.

## Worked example: creating a booking from a partner system

A typical integration follows this sequence for each shipment.

1. Request a quote with POST /v1/partner/quotes using the lane and cargo size in TEU. Show the price to your own customer.
2. Generate an idempotency key in your system, for instance from your internal order number, and keep it with the order.
3. Send POST /v1/partner/bookings with the key, the shipper and consignee details and your `partner_reference`. Sign the request as described under authentication.
4. If the call times out, resend it with the same key. The service returns the original booking if the first attempt succeeded, so you never create duplicates.
5. Store the booking identifier returned by the service and confirm the booking when your customer approves.
6. Register a webhook or poll the events endpoint sparingly to follow the shipment until it reaches `DELIVERED`.

## Troubleshooting

| Symptom | Likely cause | What to try |
|---|---|---|
| Every call returns INVALID_KEY | Wrong environment or wrong signing string | Check the base URL and that the method, path, timestamp and body match what you signed |
| Sporadic STALE_TIMESTAMP | Clock drift on your server | Synchronise the clock with a time service |
| 429 even at low volume | Several systems share one partner allowance | Total up all of your systems and spread the load |
| Booking not visible later | Created with a different partner account | Check which key created it |
| Webhook never arrives | Receiver returns non-2xx or is unreachable | Check the receiver logs and the webhook status |

## Data handling

Partner requests contain commercial data about shippers and consignees. The gateway logs request metadata, such as paths, status codes and timings, but does not store signatures or secrets. Partners should avoid putting personal data into free-text fields, since those values are visible to Harbor staff handling support cases.
