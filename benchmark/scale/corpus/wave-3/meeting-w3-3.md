# Platform weekly, 2 July

Attendees: platform engineers, Priya Nair, Lucia Fernandes, and the on-call engineer for the week.

## Agenda

1. Harbor Bus storage
2. Failover drill
3. On-call report

## Harbor Bus storage

Last month the storage used by the JetStream streams had climbed to a level that worried the platform team, because several streams were keeping messages far longer than any consumer needed.

Harbor Bus storage dropped to 48% after retention tuning.

The tuning shortened the retention on high-volume streams where consumers read within minutes, and left retention alone on streams that other teams replay for audits. Priya asked that the tracking streams be left unchanged until the Tracking team has checked its replay needs. The platform team agreed and will review those streams separately.

## Failover drill

The next regional failover drill was discussed, including who should take the incident lead role. The team agreed to rotate the role so more engineers have practised the steps in the runbook.

Failover drill scheduled for 17 July.

Lucia asked that the drill avoid the notification peak in the morning. The platform team will pick the time and announce it in advance.

## On-call report

The on-call engineer reported a quiet week with a few noisy alerts that were tuned. The alert for storage on the bus was adjusted to match the new numbers so it does not fire spuriously.

## Action items

- Platform engineers to publish the new retention settings in the platform wiki.
- Priya Nair to confirm whether tracking streams can be shortened.
- Platform engineers to send the drill invitation with the time and roles.
