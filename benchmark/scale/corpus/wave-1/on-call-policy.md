# On-call policy

This policy explains how on-call works for Harbor teams. It applies to every engineer who joins a rotation, and to leads who plan one. The goal is simple: when a customer-facing problem happens, a prepared person responds quickly, and nobody is worn out by the duty.

## Rotation

The rotation is weekly and the handoff is on Monday at 10:00 UTC. At handoff, the outgoing engineer summarizes open alerts, recent incidents and anything fragile about the service, ideally in the team channel and in a short call. The incoming engineer confirms they have received the summary before the previous engineer stands down.

Each team has a primary and a secondary on-call engineer. The primary takes the first page. The secondary is the backup if the primary cannot respond, and also helps when an incident needs a second pair of hands. The two roles rotate on the same weekly schedule, and the secondary of one week often becomes the primary of the next.

## Responding to pages

Alerts page through Pagerline. A page must be acknowledged within 5 minutes. If the primary does not acknowledge in that time, Pagerline escalates to the secondary, and after that to the team lead.

After acknowledging, the engineer:

1. Checks the relevant dashboard in Lighthouse.
2. Opens the runbook that matches the alert and follows it.
3. Decides the severity using the incident severity levels page, and starts an incident if it is SEV1 or SEV2.
4. Asks for help early. Escalating is never a failure.

## Rest and fairness

On-call engineers get a day off in lieu after a night page. A night page is one that wakes the engineer or forces them to work outside normal hours. The day can be taken in the following two weeks, and the team lead is responsible for making sure it is actually taken.

Leads should keep rotations fair. Nobody should be primary two weeks in a row except by choice, and swaps are allowed as long as both engineers agree and the schedule in Pagerline is updated before the swap takes effect.

## Preparing to join a rotation

Before your first week as primary, you should:

- Shadow a full week as secondary.
- Confirm you can reach Pagerline on your phone and that notifications break through do-not-disturb.
- Read the runbooks for your own service and skim those of its closest neighbours.
- Check that your access to Lighthouse works, and that you know how to request production access with a ticket.

## Reducing noise

Alerts that fire without needing action are a defect. If you are paged for something that did not need a human, record it in the handoff notes. The owning team reviews noisy alerts regularly and either fixes the cause or removes the alert.
