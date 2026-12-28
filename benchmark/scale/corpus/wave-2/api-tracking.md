# tracking API reference

The tracking service, owned by the Tracking team, exposes shipment events collected from carrier feeds. This page covers the REST endpoints and the webhook mechanism. All endpoints live under `/v1`, return JSON, and need a bearer access token.

## Reading events

GET /v1/shipments/{id}/events returns tracking events.

Each event has a type such as `gate_in`, `loaded`, `departed`, `arrived` or `gate_out`, a UTC timestamp, a location with a port code, and the source carrier. Events are returned newest first. Use the `cursor` parameter to page through older events; the response includes `next_cursor` while more exist. The `limit` parameter sets the page size.

You can narrow the results with `type` and `since` parameters. `since` takes an ISO 8601 timestamp.

Example response shape:

| Field | Meaning |
|---|---|
| id | Event identifier |
| type | Event type |
| occurred_at | When the event happened |
| location | Port code and optional terminal |
| source | Carrier that reported it |

## Reading the latest position

GET /v1/shipments/{id} returns the shipment with its current status and the most recent event, which is convenient when you do not need the full history.

## Webhooks

Instead of polling, subscribers can register a webhook URL with POST /v1/webhooks. Whenever a new event arrives for a subscribed shipment, the service sends an HTTP POST to the URL with the event as the JSON body.

Webhooks are signed with HMAC-SHA256. The signature of the raw request body is sent in the `X-Harbor-Signature` header, computed with a shared secret you receive when you register the webhook. Receivers should recompute the signature and reject any request that does not match. Store the shared secret in your own secret manager; never commit it to source control.

Delivery rules:

- Respond with any 2xx status within 10 seconds to acknowledge.
- Failed deliveries are retried with growing delays.
- Events may arrive more than once, so deduplicate using the event `id`.
- Order is not guaranteed across shipments, and events for one shipment should be sorted by `occurred_at`.

## Errors

| HTTP status | code | Meaning |
|---|---|---|
| 400 | INVALID_REQUEST | A parameter is malformed |
| 404 | SHIPMENT_NOT_FOUND | No such shipment |
| 429 | RATE_LIMITED | Too many requests |

## Notes

The tracking service targets a 95th percentile latency of 200 ms for event reads. Event history is kept for 90 days.

## Managing webhooks

- GET /v1/webhooks lists your registered webhooks with their status.
- DELETE /v1/webhooks/{id} removes one.
- POST /v1/webhooks/{id}/test sends a sample event so you can check your receiver and signature code.

A webhook that fails continuously for a long period is marked `suspended` and no longer receives events until you re-enable it. Reading events by cursor still works in the meantime, so no data is lost.

## Verifying a signature

Compute the HMAC-SHA256 of the raw body bytes using your shared secret, encode it as lowercase hexadecimal, and compare it to the header value using a constant-time comparison. Do not parse and re-serialise the JSON before computing the signature, since that can change the bytes.
