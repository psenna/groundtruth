# ADR-010: Postline replaces Sendwave

## Status

Status accepted; supersedes ADR-004.

## Context

ADR-004 chose Sendwave as the provider for transactional email sent by the notifications service. That choice worked while volumes were modest. As booking and tracking notifications grew, the Messaging team saw delivery delays during busy periods, and support received more tickets from customers who did not get a confirmation in time to act on it. Confirmation and cancellation emails are time-sensitive, because customers use them to decide what to do next.

The Messaging team evaluated two alternatives against the incumbent over several weeks, sending a sample of real notification traffic through each and comparing delivery time, bounce handling and operational effort.

## Decision

Email is now sent through Postline. Sendwave is retired for all transactional mail.

Reason: Postline delivers 99.9% of mail within 60 seconds versus 97% for Sendwave.

Other points that supported the decision:

- Bounce and complaint feeds are available through a simple API, which reduces the manual work support did to investigate failed deliveries.
- Per-message status is richer, so the admin view can show whether a message was accepted, delivered or bounced.
- Pricing at current volume is comparable, so cost was not a deciding factor.

## Consequences

- Templates and sender addresses were carried over, so customers see no change in the content of messages.
- The notifications service now depends on Postline for outbound mail, so its availability is part of the notifications service's own reliability story. Provider credentials are kept in Vaultline.
- Delivery status names differ from the old provider's and are mapped to the existing labels in the admin view.
- Runbooks for email delivery problems were rewritten for the new provider.

## Migration

The migration ran in stages. A configuration flag routed a growing share of traffic to Postline while the old path stayed available as a fallback. Once the share reached all traffic and a quiet observation period passed without complaints, the old path was removed from the code.

Migration finished on 21 June.

## Alternatives considered

1. Stay with Sendwave and negotiate better delivery terms. Rejected because the delivery gap was structural rather than contractual.
2. Run a self-hosted mail relay. Rejected because of the operational burden and the effort needed to maintain sender reputation.

## Follow-up

The Messaging team will review delivery metrics each quarter and report any drift in delivery time to the architecture group.

## Evaluation details

The evaluation compared three candidates on the same sample of production-like traffic. The team looked at four things: time from handoff to delivery, the share of mail accepted by recipient servers, the quality of bounce information, and how easy it was to operate. Postline came out ahead on delivery time and on the clarity of its bounce information. The third candidate was fast but lacked per-message status.

## Rollback plan

Until the migration completed, the previous sending path stayed in the code and could be re-enabled by changing the routing flag. The plan was to return all traffic to the old path if delivery times worsened or if bounce rates rose noticeably. The rollback was never needed, and the path was deleted after the observation period.

## Operational notes

- On-call engineers for notifications should check the provider's status page when delivery delays are reported.
- Delivery time and bounce rate are shown on a Lighthouse panel owned by the Messaging team.
- Sender reputation is monitored, and a drop is treated as a reason to investigate before sending more volume.
