# INC-104 identity outage

## Summary

This is the postmortem for INC-104, a SEV1 lasting 23 minutes. Logins and token validation failed across Harbor, so customers and partners could not sign in and many authenticated API calls returned errors.

## Impact

- New logins failed for all customers during the outage.
- Services validating tokens rejected requests that depended on the affected key.
- Partner API calls through the gateway failed with authentication errors.
- The identity service missed its availability target for the month.

## Timeline

| time | event |
|---|---|
| T+0 | the signing key reaches its expiry time |
| T+1 min | token issuing and validation begin to fail |
| T+3 min | Pagerline pages the Identity on-call engineer |
| T+5 min | the page is acknowledged, and the SEV1 is declared |
| T+12 min | the cause is found: the key in use has expired |
| T+18 min | a new key is generated and stored in Vaultline |
| T+23 min | identity restarts with the new key and the incident is closed |

## Root cause

Root cause: an expired signing key. Rotation was a manual task, and the reminder for it was missed during a period when the owner was away. No alert existed for approaching key expiry, so nothing warned the team before tokens stopped validating.

## What went well

- The page was acknowledged within the 5 minute target.
- Vaultline made it simple to store the new key without touching repositories.

## What went poorly

- The expiry was predictable, yet there was no warning.
- Manual rotation depended on one person.

## Actions

- Action: rotate signing keys automatically; owner Jonas Eriksen
- Add an alert that fires well before a signing key expires.
- Write a runbook for emergency key replacement.

A postmortem for a SEV1 is due within 5 working days, and this document was completed within that period.

## Detection and response notes

The first signal was a sharp rise in authentication errors in the gateway dashboard, followed by the page. The on-call engineer first suspected a deployment, since one had gone out earlier that day, and spent several minutes reviewing it. Token validation errors that mentioned an unknown or expired key redirected the search. Rolling back would not have helped, since the failure was time based.

Once the new key was in Vaultline, the identity service picked it up on restart, and services refreshed their validation keys within a minute. Partners who cached keys for longer recovered a little later.

## Communication

Status updates went to the incident channel and to the customer status page at the regular SEV1 cadence. Support prepared a short note for partners explaining that sign-in problems were resolved.

## Lessons

Any credential with an expiry date is an outage waiting for its date. Expiry should be visible, alerted on well ahead, and handled by automation instead of memory. The Identity team will also list all other certificates and keys with expiry dates and confirm each has an alert.

## Customer communication

The customer status page was updated when the SEV1 was declared and again when service returned. Support answered partner questions with the same short note.
