# Search service summary

A short orientation to the search service for people who have just joined Meridian Freight and want to know what it does, who looks after it and where to look when something seems off.

## What it is for

Search is what lets a customer or a member of staff find a shipment without already knowing exactly where it lives. You can look things up by booking reference, container number, port, consignee name or plain free text. Behind the scenes the service keeps its own search-friendly copy of shipment data and answers every query from that copy, never from the booking database directly.

## Who owns it

The Discovery team owns search, and Mei Tanaka leads that team. The service is written in Python and keeps everything in OpenSearch. It listens on port 8087, and its code is in the `harbor-search` repository. Changes to that repository need a single approval on the pull request.

## Targets

Search aims for 99.5% availability, with a p95 latency target of 400 ms. Both are looser than for booking or identity, because search is a convenience layer: if it is down, shipments can still be booked and tracked.

## A copy, not the truth

OpenSearch is the only store search uses, and it is not the system of record. Every document can be regenerated from the booking and tracking services. If the index were lost, that would be annoying, not catastrophic. Roughly 4 million shipment records currently sit in the index.

## How new data arrives

Search listens to Harbor Bus for events such as a booking being confirmed or cancelled and turns each one into an index document. Writing a document is not enough to make it findable, though. Documents show up in results only after the next refresh of the index, and that happens every 1 minute. In practice, a booking confirmed just now may take up to a minute before search returns it. Pages that must always be exact, for example the one displayed right after you book, ask the booking service directly instead.

## What you can ask it

- Exact lookups on references and container numbers.
- Prefix and fuzzy matches on names and ports.
- Filters on booking state, date range and organisation.

Every result is limited to what the caller's organisation is allowed to see. The organisation is taken from the validated token that identity issued, so search never needs to be told who is asking.

## What it depends on

| Needs | Why |
|---|---|
| OpenSearch | stores the index and runs queries |
| Harbor Bus | delivers change events |
| booking and tracking | supply the data when the index is rebuilt |
| identity | authenticates callers |

## Rebuilding and ranking

When the index has to be rebuilt, the team builds a new one next to the live one, fills it from the source services, and then flips an alias so queries move across in one step. The old index stays around briefly in case the flip needs undoing. Events that arrive during the rebuild are applied to the new index before the flip.

Ranking puts exact references first, then recent bookings, then partial matches. Ranking changes are tried on a small slice of traffic and compared with the old behaviour before a wide rollout.

## Where it runs

Assembly builds it and the release train deploys it to `eu-north` (primary) and `eu-west` (standby). The train runs every Tuesday. Credentials come from Vaultline.

## When something looks wrong

- A shipment missing from results is most often waiting for the next refresh.
- One that never turns up may belong to an organisation the user cannot see, so check the user's organisation first.
- Slow queries are usually unbounded wildcard searches. The API rejects most of them, but look in the logs for new patterns.
- If indexing falls behind, start with the Harbor Bus consumer.
- Alerts go to the Discovery on-call engineer through Pagerline, and the "Search overview" board in Lighthouse shows query latency, indexing lag and result counts.
- Incidents use the company scale: SEV1 customer-facing outage, SEV2 degraded, SEV3 minor.
