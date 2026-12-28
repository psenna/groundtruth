# search API reference

The search service, owned by the Discovery team, lets customers and staff find shipments and bookings quickly. This page describes the REST interface. Paths are under `/v1`, responses are JSON, and a bearer access token is required. Results are limited to data the caller is allowed to see.

## Searching

GET /v1/search takes a q parameter and a filter parameter.

The `q` parameter holds the free-text query. The `filter` parameter holds structured conditions joined by commas, for example `state:CONFIRMED,origin:NLRTM`. Supported filter keys:

| Key | Meaning |
|---|---|
| state | Booking state such as `CONFIRMED` or `IN_TRANSIT` |
| origin | Origin port code |
| destination | Destination port code |
| created_after | Earliest creation date |
| created_before | Latest creation date |

Free-text search covers shipment reference, consignee and port. Matching is case-insensitive and tolerates small spelling mistakes in names. A query shorter than two characters is rejected.

## Pagination

Results are paginated with a cursor, 25 per page. The response contains a `next_cursor` field when more results are available. Pass it as the `cursor` parameter on the next call. Cursors are opaque, expire after a short time, and should not be stored for long. The page size is fixed and cannot be changed.

## Response shape

Each hit contains:

- `type`: `booking` or `shipment`
- `id`: the identifier of the object
- `reference`: the shipment reference
- `consignee`: name of the consignee
- `route`: origin and destination port codes
- `score`: relevance score
- `highlight`: the matched text fragments

## Suggestions

GET /v1/search/suggest takes a `prefix` parameter and returns up to ten completions for port names and consignees, for use in typeahead fields. Call it only after the user has typed at least two characters, and debounce requests on the client.

## Errors

| HTTP status | code | Meaning |
|---|---|---|
| 400 | INVALID_QUERY | The `q` or `filter` value cannot be parsed |
| 400 | INVALID_CURSOR | The cursor is expired or malformed |
| 429 | RATE_LIMITED | Too many requests |
| 503 | SEARCH_UNAVAILABLE | The index is temporarily unavailable |

## Freshness

New and changed records become searchable after the next index refresh, so a booking created a moment ago may not appear immediately. For data that must be exact, read it from the booking API by identifier instead of searching.

## Examples

A search for a consignee name combined with a state filter is sent as `q=northwind` and `filter=state:IN_TRANSIT`. A search for a shipment reference alone needs only `q`. To continue after the first page, repeat the same request and add `cursor` with the value from `next_cursor`.

## Tips for client authors

- Debounce typeahead calls so a user typing quickly does not generate a request per keystroke.
- Always send the same `q` and `filter` when following a cursor; a cursor is tied to the query that produced it.
- Handle an empty result list as a normal outcome, not an error.
- Show a friendly message on SEARCH_UNAVAILABLE and retry after a short delay.
