# On-call in a nutshell

A short version of the on-call policy for engineers who just need the essentials.

## The rhythm

The rotation is weekly. On-call handoff is on Wednesday at 10:00 UTC.

Every team has a primary and a secondary engineer. The primary takes the first page, the secondary is the backup and a second pair of hands during incidents. Both roles move on the same weekly schedule.

## At handoff

The engineer going off duty shares a summary of open alerts, recent incidents and fragile spots, in the team channel and ideally on a brief call. The engineer coming on confirms they have it before the previous one stands down.

## When a page arrives

Pages come through Pagerline and must be acknowledged within 5 minutes. If the primary stays silent, the page moves to the secondary and then to the team lead. After acknowledging:

1. Look at the relevant Lighthouse dashboard.
2. Open the runbook that matches the alert.
3. Judge the severity, and start an incident for a SEV1 or SEV2.
4. Ask for help sooner rather than later.

## Looking after yourself

A night page, meaning one that wakes you or makes you work outside normal hours, earns a day off in lieu, to be taken within the next two weeks. Your lead makes sure you actually take it. Rotations should be fair: nobody should be primary two weeks running unless they choose to, and swaps are fine when both people agree and Pagerline is updated beforehand.

## Before your first turn

- Shadow a full week as secondary.
- Check Pagerline notifications break through do-not-disturb on your phone.
- Read your own service's runbooks and skim those of its neighbours.
- Make sure Lighthouse works for you and you know how to ask for production access with a ticket.

## Noisy alerts

An alert that fires without needing a person is a defect. Note it in your handoff so the owning team can fix the cause or remove the alert.
