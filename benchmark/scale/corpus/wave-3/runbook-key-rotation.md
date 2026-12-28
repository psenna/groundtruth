# Runbook: signing key rotation

Owner: Identity team. Applies to the keys that the identity service uses to sign access tokens. Read this if you are on call for identity, or if a security review asks you to rotate keys outside the normal schedule.

## Background

The identity service signs the tokens it issues. Other services verify those tokens with the matching public keys, which they obtain from identity. Rotating the signing key limits the damage if a key is ever exposed and keeps us from relying on one key indefinitely. The private signing keys are stored in Vaultline and are never kept in a repository or on a laptop.

## Automatic rotation

Keys rotate automatically every 90 days.

Nothing needs to be done for the scheduled rotation. The identity service creates a new key, begins signing new tokens with it, and publishes the new public key so that other services can verify tokens. The Identity team receives a notification on each rotation and checks that the verification dashboards in Lighthouse show no rise in verification failures afterwards.

## Overlap period

The old key stays valid for verification for 24 hours.

During this period tokens that were signed with the previous key continue to verify, so users do not suddenly lose their sessions. After the period, the old key is removed from the published set. The overlap is deliberately longer than the lifetime of any access token, which is short, and includes time for services that cache the key set to refresh.

## When to rotate manually

Rotate manually if any of the following is true:

- A key may have been exposed, for example it appeared in a log, a ticket or a chat message.
- A person with access to the key material has left the company or changed role in a way that requires it.
- A security review asks for a rotation before the next scheduled one.

For a suspected exposure, treat the event as an incident and follow the normal severity rules. A possible exposure of signing keys is at least a SEV2.

## Manual rotation procedure

Manual rotation uses `harborctl identity rotate-key`.

1. Open a ticket describing the reason for the rotation. Access to production needs a ticket and expires after 8 hours, so request access with the ticket reference.
2. Check the identity dashboard in Lighthouse and note the current verification failure rate, so you have a baseline.
3. Run `harborctl identity rotate-key` against the production environment. The command asks for confirmation and prints the identifier of the new key.
4. Confirm that new tokens are being signed with the new key by requesting a token from a test account and decoding its header.
5. Watch the verification failure rate for 15 minutes. It should stay close to the baseline.
6. Leave the old key in place for the overlap period described above.
7. After the overlap, confirm the old key no longer appears in the published set.
8. Record the result in the ticket and close it.

If the rotation is because of exposure and the overlap period is itself a risk, ask the incident lead whether the old key should be removed immediately. This ends all sessions signed with it, and users will need to sign in again; it is a decision for the incident lead, not for the individual running the command.

## If something goes wrong

| Symptom | Likely cause | Action |
|---|---|---|
| Verification failures rise sharply | A service has cached an old key set | Wait a few minutes for refresh; if it persists, restart the affected service |
| The command fails with a permission error | Production access expired or missing | Request access again with the ticket |
| New tokens still show the old key | The command did not complete | Run it again; if it fails twice, page the Identity lead |

Pull requests to identity need two approvals, which also applies to any change to this runbook's tooling.
