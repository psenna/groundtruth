# Runbook: booking high error rate

This runbook is for the on-call engineer of the Bookings team, or anyone helping them, when the booking service starts returning too many server errors. The booking service is written in Kotlin, stores its data in PostgreSQL 15 and listens on port 8081.

## Alert

Alert fires when the booking 5xx rate is above 2% for 5 minutes. The alert pages through Pagerline to the primary on-call engineer, who must acknowledge it within 5 minutes. Treat a sustained rate like this as at least SEV2, and as SEV1 if customers cannot create bookings at all.

## Triage

1. First step is to check the booking dashboard in Lighthouse. Look at the error rate by endpoint, the latency graphs, database connection usage and the most recent deploy markers.
2. Decide whether the errors are broad or limited to one endpoint or one customer. Broad errors usually point to a dependency or a bad release; narrow errors usually point to a particular code path or data problem.
3. Check the upstream and downstream dependencies shown on the dashboard, in particular identity, pricing and the database.

## Recent deploys

If the last deploy is under 30 minutes old, roll it back first. Do not spend time looking for the cause before the rollback; redeploy the previous tag through Assembly and watch the error rate. If the rate returns to normal, the release is the cause, and the investigation continues without the pressure of an ongoing outage.

## If the deploy is older

- Look at recent application logs for repeated exceptions and note the first time they appeared.
- Check whether the database is healthy: connection saturation, long-running queries, or replication problems. If the primary is unhealthy, follow the PostgreSQL failover runbook.
- Check whether Harbor Bus consumers are lagging, since stale events can lead to inconsistent booking states.
- Check that identity is answering requests, as failed token validation shows up as errors in booking.

## Escalation

Escalate to the Bookings team lead if not resolved in 20 minutes. Do this even if you think you are close, because the lead can bring in other teams and take over communications while you keep working.

## Communication

If the incident is SEV1, start an incident channel and follow the incident severity levels page. Post a short note in #harbor-eng with the symptom, the current status and the next update time.

## After resolution

Record the timeline, add any missing detail to this runbook, and open the postmortem if the incident was SEV1 or SEV2.
