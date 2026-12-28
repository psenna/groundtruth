# Runbook: identity login failures

The identity service authenticates customers, staff and machine clients for all of Harbor. A rise in failed logins is serious because it blocks bookings and tracking for every customer at once. This runbook is for the first responder on the Identity rota.

## Alert

Alert fires when login failures exceed 8% for 5 minutes. The rate is computed over all login attempts, so a small number of users repeatedly mistyping passwords will not trigger it. A sustained rise almost always indicates a platform problem rather than user error.

## First check

Check the signing key rotation job before anything else. Tokens are signed with a key that rotates on a schedule. If the rotation job failed or published a new key before consumers picked it up, services reject otherwise valid tokens and logins appear to fail. Look at the rotation job history in Assembly and confirm the latest key is published and that the service pods have loaded it. If a rotation is stuck, roll back to the previous key using the documented rotation procedure and ask the Identity lead to review.

## Further diagnosis

If the key rotation is healthy, work down this list:

1. Check the identity database dashboard for connection saturation or replication lag.
2. Check whether an upstream directory or single sign-on provider is returning errors.
3. Check recent deploys of identity or of services that call it. Roll back the latest change if the timing matches.
4. Look at failures by client type. If only one partner or application is affected, a credential or configuration change on their side is likely.

## Restrictions

Never disable multi-factor authentication to restore logins. Doing so would expose customer accounts to takeover and is not an approved mitigation under any severity level. If multi-factor delivery itself is the problem, escalate to the Messaging on-call and tell users that sign-in is degraded.

Do not read or copy signing keys or credentials into chats. All secrets stay in Vaultline.

## Communication

Treat a sustained outage of login as customer-facing. If users cannot sign in at all, declare SEV1 and follow the incident process. Pull requests to identity need two approvals, which also applies to any emergency fix, so involve a second reviewer early.

## Escalation

The Identity lead is Jonas Eriksen. Page him through Pagerline if the cause is not found within the first 15 minutes.
