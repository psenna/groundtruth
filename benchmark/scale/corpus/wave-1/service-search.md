# The search service

The search service lets customers and staff find shipments quickly: by booking reference, container number, port, consignee name or free text. It maintains a search-optimised copy of shipment data and answers queries against it.

## Ownership and technology

- The search service is owned by the Discovery team, led by Mei Tanaka.
- It is written in Python and stores data in OpenSearch.
- It listens on port 8087.
- The code lives in the `harbor-search` repository.

OpenSearch is the only datastore. It is not a system of record: every document can be rebuilt from the booking and tracking services, so losing the index is an inconvenience rather than a data loss.

## Service level objectives

- Availability SLO is 99.5%; p95 latency target is 400 ms.

Lighthouse has a "Search overview" board, with query latency, indexing lag and result-count panels. Alerts page the Discovery on-call engineer through Pagerline.

## Indexing

The service consumes events from Harbor Bus, such as booking confirmation and cancellation, and converts them into index documents. Documents are written continuously, but they only become visible to queries when the index is refreshed.

- The search index is refreshed every 5 minutes.

This means a newly confirmed booking may take up to 5 minutes to appear in search results. Screens that need immediate accuracy, such as the page shown right after booking, read directly from the booking service instead.

- The index holds about 4 million shipment records.

At that size a full rebuild is possible within a maintenance window, and the Discovery team rehearses it periodically.

## Query features

- Exact match on references and container numbers.
- Prefix and fuzzy matching on names and ports.
- Filters by booking state, date range and organisation.
- Results are always scoped to what the caller's organisation may see; the service gets the organisation from the validated token.

## Dependencies

| Dependency | Use |
|---|---|
| OpenSearch | Index storage and query execution |
| Harbor Bus | Source of change events |
| booking, tracking | Source data for rebuilds |
| identity | Caller authentication |

## Deployment

The service is built in Assembly and deployed to `eu-north` (primary) and `eu-west` (standby) through the release train, every second Thursday. Credentials come from Vaultline.

## Operating notes

- Slow queries are usually unbounded wildcard searches; the API rejects most of them, but check logs for new patterns.
- If indexing lag grows, check the Harbor Bus consumer first.
- Incident levels follow the company scale: SEV1 customer-facing outage, SEV2 degraded, SEV3 minor.

Pull requests to `harbor-search` need one approval.

## Rebuilding the index

A rebuild creates a fresh index alongside the live one, fills it from the source services and then switches an alias so queries move over in one step. The old index is kept briefly in case the switch must be reversed. During a rebuild, live indexing continues, and events that arrive meanwhile are applied to the new index before the switch.

## Relevance tuning

The Discovery team tunes how results are ranked. Exact references always rank first, followed by recent bookings, then partial matches. Changes to ranking are tried first on a small share of traffic and compared against the previous behaviour before being rolled out widely.

## Support questions

- A shipment that does not appear in search yet is usually waiting for the next refresh.
- A shipment that never appears may belong to an organisation the user cannot see; check the user's organisation.
