# Platform weekly, 17 September

**Attendees:** Platform team, plus representatives from Bookings, Billing and Messaging.
**Format:** Weekly platform meeting, 30 minutes.

## Agenda

1. Release train cadence
2. Pipeline maintenance
3. Status of the Assembly upgrade

## Discussion

### Release cadence

The group reviewed how the release train has worked over the past months. Teams said that the gap between releases made fixes wait too long, and that a weekly rhythm with a fixed weekday would be easier to plan around. Messaging pointed out that a Tuesday release leaves the rest of the week to watch for problems, which is better than shipping late in the week. Billing asked for the change to be announced early so that month-end work is not caught out.

Decision: move releases to Tuesdays.

The Platform team will keep the release train process otherwise unchanged, including the freeze rules and the rollback procedure.

### Pipeline maintenance

Assembly needs configuration changes for the new schedule, including the cut-off time for changes to enter a release and the reminder messages that go to team leads.

### Assembly upgrade

The upgrade is on track and does not depend on the release change. A separate note will be sent before the maintenance window.

## Decisions

- Decision: move releases to Tuesdays.

## Action items

- Action: Platform team to update the pipeline by 1 October.
- Platform team to send an announcement to all engineering teams once the pipeline is ready.
- Billing and Messaging leads to flag any month-end conflicts.
