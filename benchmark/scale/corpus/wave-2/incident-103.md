# INC-103 tracking delay

## Summary

This is the postmortem for INC-103, a SEV3 lasting 90 minutes. Shipment status pages showed late or repeated updates for containers on one carrier. Customers could still book and view shipments, so the impact stayed minor.

## Impact

- Customers of one carrier saw the same status event several times in the shipment history.
- Latest-state reads on affected shipments lagged behind real positions.
- Tracking latency for other carriers stayed within its 200 ms target.

## Timeline

| time | event |
|---|---|
| T+0 | the carrier feed begins sending batches |
| T+20 min | the ingest queue grows and event processing slows |
| T+35 min | a Messaging engineer reports repeated notifications to a customer |
| T+45 min | the Tracking on-call engineer confirms duplicate events in the feed |
| T+70 min | the carrier is asked to stop resending, and the backlog starts to drain |
| T+90 min | the queue is empty and the incident is closed |

## Root cause

A carrier feed sent duplicate events. Root cause: no de-duplication on carrier id and timestamp. Tracking accepted every event it received, so duplicates were stored and processed, which inflated the queue and generated repeated updates downstream.

## What went well

- The feed problem was isolated to one carrier quickly once someone looked at the raw events.
- Other carriers were not affected.

## What went poorly

- Nothing in ingestion detected repeated events.
- The duplicate pattern was only noticed because of customer-visible symptoms.

## Actions

- Add a de-duplication step on carrier id and timestamp at ingestion.
- Add a Lighthouse panel showing the share of events rejected as duplicates.
- Clean up the duplicate rows already stored for the affected shipments.

Owners will be recorded in the Tracking team backlog.

## Detection and response notes

The incident was first noticed through customer-visible symptoms, not monitoring. The Tracking on-call engineer compared raw feed payloads with stored events and found identical pairs of carrier id and timestamp. Because the carrier sends batches, the repeated batches appeared as bursts, which explains why the queue grew in steps instead of steadily.

Draining the backlog was slow because each duplicate still went through full processing. After the carrier stopped resending, the queue cleared at the normal rate.

## Follow-up

A SEV3 does not require a formal postmortem, but the team chose to write one because the cause was a gap in ingestion that other carriers could trigger. Progress will be reviewed in the Tracking team's regular planning.

## Lessons

Data from external feeds can never be assumed unique. Ingestion should define what makes an event the same event, and enforce it at the edge. Duplicates are cheaper to drop on arrival than to find later across storage and downstream consumers.

## Customer communication

Support told affected customers that repeated entries in their shipment history were a display issue and that the shipment itself was unaffected. Once the cleanup finished, the repeated entries were removed from the history.
