# INC-111 tracking carrier outage

**Type:** Postmortem
**Service:** tracking
**Severity:** SEV3
**Status:** Closed

## Summary

A carrier integration stopped delivering position updates, and shipments from that carrier showed old positions in the app. The incident was a SEV3 lasting 2 hours. It was minor because no booking, payment or notification flow depends on live positions, but customers who watched a map saw a vessel that appeared not to move.

## What happened

A carrier feed was down; positions were stale. The carrier's endpoint returned errors for the whole period, and the tracking service kept serving the last position it had stored. Because nothing marked those positions as old, the UI presented them as current.

## Timeline

All times are UTC.

| Time | Event |
|---|---|
| 13:10 | The carrier feed starts returning errors. |
| 13:40 | The ingestion lag panel in Lighthouse crosses its warning line. |
| 14:05 | A customer writes to support about a shipment that has not moved. |
| 14:15 | The Tracking on-call engineer confirms the carrier outage and posts in the incident channel. |
| 15:10 | The carrier restores its feed and the backlog is drained. |
| 15:15 | Positions are current again; the incident is closed. |

## Impact

- Positions for one carrier were stale for the duration.
- Several customers contacted support, and support answered with a short standard message.
- No data was lost: the carrier replayed its events after recovery.

## Lessons

- The warning in Lighthouse was visible but did not page anyone, which is correct for a SEV3, but nobody was watching the panel.
- Customers cannot tell a quiet vessel from a broken feed.

## Action items

- Action: show last-known-position age in the UI, so a position several hours old is clearly labelled.
- Add the per-carrier lag to the weekly operations review.
- Ask the carrier for a status contact so that outages are announced to us before customers notice.
