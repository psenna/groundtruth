# Platform weekly, 4 April

Weekly meeting of the Platform team and invited service owners.

## Attendees

Platform engineers, plus representatives from Tracking and Messaging, who are the heaviest users of the event bus.

## Agenda

1. Harbor Bus capacity
2. Assembly pipeline queue times
3. Dashboard cleanup in Lighthouse

## Discussion

### Harbor Bus capacity

Harbor Bus storage reached 61% of capacity. Growth comes mainly from tracking events and from longer stream retention that some consumers asked for. Nobody is worried about the current level, but the team wants to stay well ahead of growth, since adding nodes to a JetStream cluster takes planning and a rebalancing step.

The representatives from Tracking and Messaging agreed to review whether all their streams need the retention they have now.

### Assembly queue times

Queue times during the afternoon peak are still higher than wanted. The team will look at splitting long jobs before adding runners.

### Lighthouse cleanup

Several stale dashboards will be archived. Owners will get a list by email.

## Action items

- Action: Platform team to add 2 nodes by 18 April
- Tracking and Messaging to review stream retention
- Platform team to send the list of stale dashboards

## Notes

The two new nodes will be added one at a time with a rebalancing check between them, so that consumers see no interruption. The team will post a heads-up in the platform channel before each step.

## Next steps

Platform will report the new storage percentage at the following weekly, once the nodes are in place.

Minutes were shared with all attendees the same day.
