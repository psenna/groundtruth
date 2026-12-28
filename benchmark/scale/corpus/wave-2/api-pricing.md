# pricing API reference

The pricing service, owned by the Pricing team, calculates freight quotes for lanes between ports. This page describes its public REST API. All endpoints are under `/v1`, accept and return JSON, and require a bearer access token.

## Creating a quote

POST /v1/quotes returns a quote valid for 15 minutes.

Request body:

| Field | Type | Description |
|---|---|---|
| origin_port | string | Origin port code |
| destination_port | string | Destination port code |
| cargo_teu | number | Cargo size in TEU; a 40-foot container is 2 TEU |
| ready_date | date | Requested collection date |
| currency | string | Optional, `EUR` or `USD` |

Quotes are priced in euros and US dollars. If `currency` is omitted, the quote is returned in euros. The response carries a `quote_id`, the base rate, the fuel surcharge of 8.5% of the base rate, any other line items, the total, and an `expires_at` timestamp.

After the quote expires, a booking that references its `quote_id` is rejected and the client must request a new quote. Requesting a quote does not reserve capacity.

## Reading a quote

GET /v1/quotes/{id} returns a previously issued quote, including after it has expired, so that support staff can look at what a customer was shown. An expired quote has `status` set to `expired`.

## Listing rates

GET /v1/lanes lists the lanes that currently have rates, with the earliest and latest dates for which rates exist. It supports a `port` filter and a `cursor` parameter for pagination.

## Errors

Errors use an envelope with `code`, `message` and `request_id`.

| HTTP status | code | Meaning |
|---|---|---|
| 400 | INVALID_REQUEST | A field is missing or malformed |
| 404 | QUOTE_NOT_FOUND | Unknown quote identifier |
| 404 | RATE_NOT_FOUND | See below |
| 429 | RATE_LIMITED | Too many requests |

Error code RATE_NOT_FOUND means no rate exists for the lane. This happens for unsupported port pairs or for dates outside the published rate window. Clients should tell the customer the lane is not available and may offer to contact sales.

## Behaviour notes

- Quote results come from a cache backed by Redis and PostgreSQL 15, so two identical requests close together return the same figures.
- The pricing service targets a 95th percentile latency of 120 ms for quote creation.
- Prices are returned with two decimal places and are not rounded for display; do the rounding in your own client if needed.

## Usage tips

Request a quote only when the customer has completed lane and cargo details, rather than on every keystroke. Store the `quote_id` with the draft booking, and refresh the quote if the customer returns after it has expired.

## Example exchange

A request for a 2 TEU cargo between two ports returns a body with the following fields: `quote_id`, `lane`, `currency`, `base_rate`, `fuel_surcharge`, `total`, `status` and `expires_at`. The `status` is `valid` while the quote can be used and `expired` afterwards.

## Retrying and idempotency

Quote creation is safe to retry because it has no side effects other than storing the quote. If a request times out, send it again; you may receive a different `quote_id` for the same inputs, and either one is usable until it expires. Do not cache quotes on the client beyond their expiry time.

## Versioning

New fields may be added to responses at any time, so clients should ignore fields they do not know. Breaking changes are published under a new version path and announced to API users ahead of time.
