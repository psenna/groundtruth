# Architecture sync, 11 June

Attendees: Lucia Fernandes, Jonas Eriksen, Priya Nair, Ana Ribeiro, and two engineers from the platform group.

## Agenda

1. Email delivery for notifications
2. Event naming on Harbor Bus
3. Open questions

## Email delivery

Lucia summarised how email delivery from the notifications service has been going. Delivery is mostly reliable, but the team has spent a disproportionate amount of time on the current provider's reporting, which does not give a clear per-message status when a mail is deferred. Support has asked several times for better visibility when a customer says they never received a booking confirmation.

The group compared the options and agreed that the other provider's delivery events are easier to consume from a Redis-backed worker, and that their pricing is acceptable at current volume. Nobody objected to the move.

Decision: move email to Postline.

Priya asked whether tracking alerts to customers would be affected. Lucia confirmed they go through the same email path, so they move together and no separate change is needed on the Tracking side.

## Event naming

Short discussion of topic names on Harbor Bus. A reminder that topics follow `harbor.<service>.<event>` and that new events should be announced in the platform channel before they are published. No change agreed.

## Action items

- Action: Lucia Fernandes to plan the migration by 21 June.
- Ana Ribeiro to list which booking emails have templates that must be re-checked after the move.
- Jonas Eriksen to confirm that account verification emails are included in the plan.

## Notes

The plan should include a way to send a small share of messages through the new provider first, and a rollback path that can be used without a deploy. Credentials for the new provider are to be stored in the company secret store, not in the repository.
