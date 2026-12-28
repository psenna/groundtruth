# Incident severity levels

Every incident at Meridian Freight is classified by severity. The level decides who is involved, how often people hear about progress, and what follow-up is required. When in doubt between two levels, choose the higher one and lower it later.

## Definitions

SEV1 is a customer-facing outage, SEV2 is degraded service, SEV3 is minor.

| Level | Meaning | Typical example |
|---|---|---|
| SEV1 | Customers cannot use a core part of Harbor | Booking is failing for most customers |
| SEV2 | Harbor works, but slowly or with part of its function missing | Tracking updates are delayed by several minutes |
| SEV3 | A small problem with a workaround or a narrow impact | A cosmetic fault in one partner report |

## Running a SEV1

The on-call engineer who confirms a SEV1 starts an incident channel and names an incident lead. The lead coordinates the work, and others investigate. During a SEV1 the incident lead posts a status update every 30 minutes, even if the update is only that work is continuing. The updates are written for people outside engineering, so they avoid jargon.

A SEV2 is handled by the owning team with a named incident lead, and updates are posted as the situation changes. A SEV3 is tracked as an ordinary ticket and fixed in normal working time.

## After the incident

A postmortem is due within 5 working days of a SEV1 or SEV2. It is blameless: it describes what happened, how it was detected, what helped, what slowed people down and which actions will reduce the chance of a repeat. Actions are given an owner and are tracked until they are done. Postmortems are stored in the incidents section of the handbook.

## Changing the level

The incident lead may raise or lower the level as facts emerge. Record the change and the reason in the incident channel so the timeline stays clear.
