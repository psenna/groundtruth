# INC-105 search index corruption

## Summary

INC-105 was a SEV2 lasting 3 hours. Search results for a large share of customers were incomplete or wrong while the main index was in a damaged state. Bookings and tracking were unaffected, and customers who knew their shipment reference could still reach it through direct links. The Discovery team led the response.

## Impact

- Free-text shipment search returned missing results for roughly half of queries.
- Support agents lost the ability to find shipments by consignee name and had to use references.
- No data was lost: the source of truth for shipments remains in the booking and tracking services, and search only holds a derived copy.

## Timeline

All times are on the day of the incident, in UTC.

| Time | Event |
|---|---|
| 09:10 | An engineer starts a scheduled rebuild of the search index to apply new field mappings. |
| 09:40 | Error rates on search queries begin to rise. |
| 09:55 | Pagerline alerts the on-call engineer for search. |
| 10:00 | Incident declared as SEV2 and an incident channel opened. |
| 10:35 | The team confirms the index is inconsistent and queries are hitting a half-rebuilt state. |
| 11:15 | Decision to build a fresh index from source data rather than repair the damaged one. |
| 12:10 | The fresh index is complete and verified against sample queries. |
| 12:50 | Traffic is switched to the new index and results return to normal. |

## Root cause

Root cause: a rebuild ran in place instead of into a new index.

The rebuild tooling wrote to the live index directly. While it ran, documents were deleted and re-added, so queries saw a partial set. Existing documentation described building into a separate index and switching over, but nothing in the tooling enforced it, and the engineer followed an older shorter procedure.

## What went well

- Alerting caught the rise in errors within minutes.
- Because search is a derived copy, rebuilding from source was safe and predictable.
- Support was kept informed with regular updates through the incident channel.

## What went badly

- The first hour went into looking for an infrastructure fault before anyone checked whether a rebuild was running.
- The old procedure was still easy to find in the wiki.

## Action items

- Action: block in-place rebuilds; owner Mei Tanaka.
- Update the wiki so only the build-and-switch procedure is documented.
- Add a note about running rebuilds to the incident channel topic so responders see them quickly.

The postmortem was reviewed within the required period and shared with the engineering group.

## Detection and response notes

The alert that paged the on-call engineer was based on query error rate, which is a useful signal but arrives after customers are already affected. The Discovery team discussed adding a check that compares document counts between the index and its source, which would reveal a half-built index before queries suffer.

During the response, the team kept a running log in the incident channel. Three people shared the work: one engineer investigated the index, one drove the rebuild into a fresh index, and one handled communication with support. Splitting roles this way kept the investigation focused and stopped duplicated effort.

## Customer communication

Support posted a short banner in the help centre stating that search results might be incomplete. Agents were given a workaround: look shipments up by reference instead of by name. Once the new index was live, the banner was removed and a follow-up note was sent to the agents who had raised tickets during the incident.

## Lessons

- A derived datastore is cheap to rebuild, but only if the rebuild does not touch the live copy.
- When a symptom appears shortly after planned work, check the planned work first.
- Procedures in the wiki should exist in one version only; two versions invite the wrong one to be followed.
