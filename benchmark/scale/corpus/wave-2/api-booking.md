# booking API reference

This page documents the public REST API of the booking service, owned by the Bookings team. Requests and responses use JSON over HTTPS. All endpoints are versioned under `/v1` and require a bearer access token issued by the identity service. Booking states are `DRAFT`, `CONFIRMED`, `IN_TRANSIT`, `DELIVERED` and `CANCELLED`.

## Creating a booking

POST /v1/bookings creates a booking and requires an Idempotency-Key header.

The key is any string of up to 64 characters that is unique for the logical request. If you send the same key again with the same body, the original response is returned and no second booking is created. Idempotency keys for booking creation are valid for 24 hours. Sending a key that has been used with a different body returns a conflict error.

Request body fields:

| Field | Type | Description |
|---|---|---|
| origin_port | string | Port code of the origin |
| destination_port | string | Port code of the destination |
| cargo_teu | number | Cargo size in TEU; a 40-foot container is 2 TEU |
| ready_date | date | Earliest date the cargo can be collected |
| quote_id | string | Optional quote from the pricing API |
| reference | string | Optional customer reference |

A successful call returns HTTP 201 with the new booking in state `DRAFT`, along with its identifier and the rate used.

## Reading a booking

GET /v1/bookings/{id} returns the booking.

The response includes the state, the lane, cargo size, the price breakdown including the fuel surcharge, and timestamps for each state change. An unknown identifier returns HTTP 404.

## Listing bookings

GET /v1/bookings returns bookings for the authenticated customer, newest first. It supports the filters `state`, `origin_port`, `destination_port` and `created_after`.

Page size defaults to 50 and is at most 200. Use the `page_size` parameter to change it. The response contains a `next_cursor` value when more results exist; pass it back as `cursor` to fetch the next page.

## Confirming and cancelling

- POST /v1/bookings/{id}/confirm moves a `DRAFT` booking to `CONFIRMED`.
- POST /v1/bookings/{id}/cancel moves a booking to `CANCELLED`.

Cancellation is free for 24 hours after confirmation. After that, the cancellation terms of the contract apply. Cancelling after the free window has passed returns an error unless the request sets `accept_fee` to true.

## Errors

Errors use a consistent envelope with `code`, `message` and a `request_id` for support.

| HTTP status | code | Meaning |
|---|---|---|
| 400 | INVALID_REQUEST | A field is missing or malformed |
| 404 | BOOKING_NOT_FOUND | No such booking for this customer |
| 409 | IDEMPOTENCY_CONFLICT | Key reused with a different body |
| 409 | BOOKING_WINDOW_CLOSED | See below |
| 429 | RATE_LIMITED | Too many requests |

Error code BOOKING_WINDOW_CLOSED means the free cancellation window has passed. Clients should show the customer the applicable fee and offer to retry with `accept_fee` set.

## Latency expectations

The booking service targets a 95th percentile latency of 300 ms for these endpoints. Listing with large page sizes can be slower, so prefer smaller pages with cursors.
