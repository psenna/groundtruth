# Incident process update

This page records a change to how often status updates are posted during serious incidents. It applies to every Harbor team and replaces the cadence that was described in earlier versions of the incident process.

## What changes

During a SEV1 the incident lead posts a status update every 20 minutes.

The update goes to the incident channel and to the status page used by customer support. Each update should say what is known, what is being tried and when the next update is due. If nothing has changed, say so; a short "no change, still investigating the database" is better than silence.

SEV2 updates stay hourly.

SEV3 incidents do not need a fixed cadence. The owning team posts an update when something meaningful happens and closes the incident when done.

## Why

Customer support asked for faster updates during outages that affect customers directly, because they were fielding calls while the channel was quiet. A shorter interval during a SEV1 gives them something current to pass on without disturbing the people working on the fix.

## Reminders that did not change

- SEV1 is a customer-facing outage, SEV2 is degraded, SEV3 is minor.
- Pages are acknowledged within 5 minutes.
- A postmortem is due within 5 working days of a SEV1 or SEV2.

## Practical tips

- Set a timer when the incident starts so the next update is not forgotten.
- If you are the only responder, ask the secondary on-call engineer to take over updates while you work on the fix.
- Hand the incident lead role over explicitly in the channel when someone else takes it.
