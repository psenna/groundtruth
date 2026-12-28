# INC-112 identity key mismatch

**Type:** Postmortem
**Service:** identity
**Severity:** SEV2
**Status:** Closed

## Summary

Some users were rejected with authentication errors after logging in, depending on which region handled the next request. The incident was a SEV2 lasting 40 minutes. Login itself worked, but tokens issued in one region were refused in the other, so users saw intermittent "session invalid" screens and clients retried repeatedly.

## Background

Identity issues signed access tokens, and every other service validates them against the published signing keys. Harbor runs in two regions, `eu-north` (primary) and `eu-west` (standby). Signing keys are rotated on a schedule, and the rotation is applied to each region in turn.

## Root cause

Root cause: two regions used different signing key versions. A routine rotation had completed in one region while the other still held the previous key as the active signer. Tokens signed in the first region carried a key the second region did not yet trust as current, and validators picked a key without any hint about which version had signed the token.

## Timeline

All times are UTC.

| Time | Event |
|---|---|
| 08:02 | Rotation finishes in the first region. |
| 08:09 | Error rate for token validation begins to rise. |
| 08:14 | Pagerline pages the Identity on-call engineer, who acknowledges within the 5 minute window. |
| 08:20 | The incident is declared SEV2 and status updates start. |
| 08:31 | The mismatch is traced to key versions. |
| 08:38 | The second region is brought to the same key version. |
| 08:42 | Error rate returns to normal and the incident is resolved. |

## Impact

- About one in three authenticated requests failed during the peak of the incident.
- Mobile clients retried aggressively, which raised load on identity for a short time.
- No tokens were accepted that should have been refused; the failure was in the safe direction.

## Resolution

The second region was updated so both regions signed with the same version. Existing tokens remained valid because both key versions were still published. Users who had been logged out signed in again without further action.

## What we learned

- Validators had no way to know which key version signed a token, so they tried the wrong one first.
- The rotation procedure did not require confirming that both regions agreed before declaring it done.
- Rotation was applied outside the usual release train, so it had no second reviewer on the change.

## Action items

- Action: store key version in the token header. Validators will then select the matching key directly.
- Change the rotation checklist so that it ends with a comparison of active key versions in both regions.
- Add an alert on a rising share of token validation failures per region.
- Review the postmortem with the Platform team, since the rotation tooling is shared.

The postmortem was completed within the 5 working days required for a SEV2.

## Detection notes

The first sign was a rise in 401 responses from the booking and tracking services, not from identity itself, which made the early minutes confusing. Dashboards for identity showed healthy login rates because issuing tokens never failed. Only the validation side showed the problem.

## Communication

Status updates were posted in the incident channel while the incident was open, and support received a short customer-facing message explaining that some users might need to sign in again. No partner-facing notice was needed because partner API keys do not use these tokens.
